import Foundation

/// Files the page hands to the share sheet, written to tmp/shared/<uuid>/<name>. The share sheet and the app
/// the person picks read them from there; they are removed when RhythmDesk next starts.
enum SharedFiles {
    static let maxNameBytes = 200
    private static let defaultName = "RhythmDesk"
    private static let unsafe = CharacterSet(charactersIn: "/\\:*?\"<>|").union(.controlCharacters)

    static var root: URL {
        FileManager.default.temporaryDirectory.appendingPathComponent("shared", isDirectory: true)
    }

    /// Writes each {name, data (base64)} and returns the file URLs, in order.
    static func write(_ files: [[String: Any]]) throws -> [URL] {
        let folder = root.appendingPathComponent(UUID().uuidString.lowercased(), isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        var used = Set<String>()
        var urls: [URL] = []
        for file in files {
            guard let encoded = file["data"] as? String, let data = Data(base64Encoded: encoded) else {
                throw CocoaError(.fileReadCorruptFile)
            }
            let name = unusedName(safeName(file["name"] as? String ?? ""), in: &used)
            let url = folder.appendingPathComponent(name, isDirectory: false)
            try data.write(to: url, options: .atomic)
            urls.append(url)
        }
        return urls
    }

    static func removeAll() {
        try? FileManager.default.removeItem(at: root)
    }

    /// A file name without path separators, characters Files rejects or a leading dot, at most
    /// maxNameBytes bytes of UTF-8; shortened before its extension (".rhythm.json" counts as one).
    static func safeName(_ raw: String) -> String {
        let scalars = raw.unicodeScalars.map { unsafe.contains($0) ? "_" : $0 }
        var name = String(String.UnicodeScalarView(scalars)).trimmingCharacters(in: .whitespacesAndNewlines)
        while name.hasPrefix(".") { name.removeFirst() }
        if name.isEmpty { name = defaultName }
        guard name.utf8.count > maxNameBytes else { return name }
        let suffix = name.lowercased().hasSuffix(".rhythm.json") ? String(name.suffix(12))
            : name.range(of: ".", options: .backwards).map { String(name[$0.lowerBound...]) } ?? ""
        var base = String(name.dropLast(suffix.count))
        let keep = suffix.utf8.count < maxNameBytes / 2 ? suffix : ""
        while !base.isEmpty && base.utf8.count + keep.utf8.count > maxNameBytes { base.removeLast() }
        return base.isEmpty ? defaultName + keep : base + keep
    }

    /// Two files of one share with the same name: the second becomes "name (2).ext", and so on.
    private static func unusedName(_ name: String, in used: inout Set<String>) -> String {
        var candidate = name
        var number = 2
        while used.contains(candidate.lowercased()) {
            let dot = name.lowercased().hasSuffix(".rhythm.json") ? name.index(name.endIndex, offsetBy: -12)
                : name.range(of: ".", options: .backwards)?.lowerBound ?? name.endIndex
            candidate = String(name[..<dot]) + " (\(number))" + String(name[dot...])
            number += 1
        }
        used.insert(candidate.lowercased())
        return candidate
    }
}
