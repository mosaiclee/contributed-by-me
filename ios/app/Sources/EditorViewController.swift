import UIKit
import WebKit

/// Shows the editor page (index.html, built by tools/build_ios_page.py) and serves its bridge
/// (ios/source/bridge.js): files the page shares or saves go to the iOS share sheet, and score files opened
/// in RhythmDesk from other apps go to the page.
final class EditorViewController: UIViewController {
    /// The page's origin, as on Android. The local library (localStorage, IndexedDB) belongs to it.
    static let origin = URL(string: "https://rhythmdesk.invalid/")!
    /// Larger received files are reported instead of read, as on Android.
    static let maxReceivedBytes = 32 * 1024 * 1024

    private var webView: WKWebView!
    private var pageReady = false
    private var received: [[String: String]] = []

    override var preferredStatusBarStyle: UIStatusBarStyle { .darkContent }

    override func loadView() {
        let configuration = WKWebViewConfiguration()
        configuration.allowsInlineMediaPlayback = true
        configuration.mediaTypesRequiringUserActionForPlayback = []
        configuration.userContentController.addScriptMessageHandler(
            MessageProxy(self), contentWorld: .page, name: "rhythmDesk")
        let webView = WKWebView(frame: .zero, configuration: configuration)
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.allowsLinkPreview = false
        webView.allowsBackForwardNavigationGestures = false
        webView.backgroundColor = .white
        webView.scrollView.contentInsetAdjustmentBehavior = .never
        if #available(iOS 16.4, *) { webView.isInspectable = true }
        self.webView = webView

        // The page keeps to the safe area, as in Safari: nothing under the notch or the home indicator.
        let root = UIView()
        root.backgroundColor = .white
        webView.translatesAutoresizingMaskIntoConstraints = false
        root.addSubview(webView)
        let safe = root.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            webView.topAnchor.constraint(equalTo: safe.topAnchor),
            webView.bottomAnchor.constraint(equalTo: safe.bottomAnchor),
            webView.leadingAnchor.constraint(equalTo: safe.leadingAnchor),
            webView.trailingAnchor.constraint(equalTo: safe.trailingAnchor),
        ])
        view = root
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        loadPage()
    }

    private func loadPage() {
        pageReady = false
        guard let url = Bundle.main.url(forResource: "index", withExtension: "html"),
              let html = try? String(contentsOf: url, encoding: .utf8) else { return }
        webView.loadHTMLString(html, baseURL: Self.origin)
    }

    // MARK: Files from other apps

    /// Reads each file now (the URL may be readable only during this call) and hands the texts to the page
    /// once it has loaded.
    func receive(_ urls: [URL]) {
        guard !urls.isEmpty else { return }
        received += urls.map(Self.read)
        deliver()
    }

    private static func read(_ url: URL) -> [String: String] {
        var file = ["name": url.lastPathComponent]
        let scoped = url.startAccessingSecurityScopedResource()
        defer { if scoped { url.stopAccessingSecurityScopedResource() } }
        if let data = try? Data(contentsOf: url, options: .mappedIfSafe), data.count <= maxReceivedBytes,
           var text = String(data: data, encoding: .utf8) {
            if text.hasPrefix("\u{FEFF}") { text.removeFirst() }
            file["text"] = text
        }
        // The copy iOS made for this app (Documents/Inbox) is not needed once read.
        if let documents = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first {
            let inbox = documents.appendingPathComponent("Inbox", isDirectory: true).standardizedFileURL.path + "/"
            if url.standardizedFileURL.path.hasPrefix(inbox) { try? FileManager.default.removeItem(at: url) }
        }
        return file
    }

    private func deliver() {
        guard pageReady, !received.isEmpty else { return }
        let files = received
        received = []
        webView.callAsyncJavaScript("return rhythmDeskOpenFiles(files)", arguments: ["files": files],
                                    in: nil, in: .page) { _ in }
    }

    // MARK: Share sheet

    fileprivate func handle(_ message: WKScriptMessage, reply: @escaping (Any?, String?) -> Void) {
        guard let body = message.body as? [String: Any], body["type"] as? String == "share",
              let files = body["files"] as? [[String: Any]], !files.isEmpty else {
            reply("failed", nil)
            return
        }
        let presenter = topPresenter()
        // A second tap while a share sheet is open does nothing.
        if presenter is UIActivityViewController {
            reply("cancelled", nil)
            return
        }
        let urls: [URL]
        do { urls = try SharedFiles.write(files) } catch {
            reply("failed", nil)
            return
        }
        let sheet = UIActivityViewController(activityItems: urls, applicationActivities: nil)
        var replied = false
        sheet.completionWithItemsHandler = { _, completed, _, _ in
            guard !replied else { return }
            replied = true
            reply(completed ? "shared" : "cancelled", nil)
        }
        if let popover = sheet.popoverPresentationController {
            popover.sourceView = view
            popover.sourceRect = CGRect(x: view.bounds.midX, y: view.bounds.midY, width: 0, height: 0)
            popover.permittedArrowDirections = []
        }
        presenter.present(sheet, animated: true)
    }

    private func topPresenter() -> UIViewController {
        var top: UIViewController = self
        while let next = top.presentedViewController, !next.isBeingDismissed { top = next }
        return top
    }

    // MARK: Dialogs (confirm() and alert() in the page)

    private func showAlert(_ message: String, cancel: (() -> Void)?, ok: @escaping () -> Void) {
        guard view.window != nil else {
            if let cancel { cancel() } else { ok() }
            return
        }
        let alert = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        if let cancel {
            alert.addAction(UIAlertAction(title: Words.cancel, style: .cancel) { _ in cancel() })
        }
        alert.addAction(UIAlertAction(title: Words.ok, style: .default) { _ in ok() })
        topPresenter().present(alert, animated: true)
    }
}

extension EditorViewController: WKNavigationDelegate {
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        pageReady = true
        deliver()
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        loadPage()
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else {
            decisionHandler(.cancel)
            return
        }
        let scheme = url.scheme?.lowercased() ?? ""
        let mainFrame = navigationAction.targetFrame?.isMainFrame ?? true
        if scheme == "about" || url.host == Self.origin.host {
            decisionHandler(.allow)
        } else if scheme == "blob" || scheme == "data" {
            // Leaving the editor for a file's raw contents would lose the editor; frames may show them.
            decisionHandler(mainFrame ? .cancel : .allow)
        } else {
            if ["http", "https", "mailto"].contains(scheme) { UIApplication.shared.open(url) }
            decisionHandler(.cancel)
        }
    }
}

extension EditorViewController: WKUIDelegate {
    /// Links with target="_blank" (the studio's website) open in Safari.
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = navigationAction.request.url, ["http", "https"].contains(url.scheme?.lowercased() ?? "") {
            UIApplication.shared.open(url)
        }
        return nil
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        showAlert(message, cancel: nil, ok: completionHandler)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        showAlert(message, cancel: { completionHandler(false) }, ok: { completionHandler(true) })
    }
}

/// The user content controller keeps its handlers alive; this keeps the editor out of that cycle.
private final class MessageProxy: NSObject, WKScriptMessageHandlerWithReply {
    private weak var editor: EditorViewController?

    init(_ editor: EditorViewController) { self.editor = editor }

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage,
                               replyHandler: @escaping (Any?, String?) -> Void) {
        guard let editor else {
            replyHandler("failed", nil)
            return
        }
        editor.handle(message, reply: replyHandler)
    }
}

/// Dialog buttons in the person's language: Chinese or English, like the editor.
private enum Words {
    static let chinese = Locale.preferredLanguages.first?.lowercased().hasPrefix("zh") ?? false
    static var ok: String { chinese ? "好" : "OK" }
    static var cancel: String { chinese ? "取消" : "Cancel" }
}
