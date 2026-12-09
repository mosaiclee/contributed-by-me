import UIKit

/// One window with the editor. Score files opened in RhythmDesk from other apps (Open in, Share, Files)
/// arrive here, at launch or while running, and go to the editor.
final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?
    private let editor = EditorViewController()

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession,
               options connectionOptions: UIScene.ConnectionOptions) {
        guard let windowScene = scene as? UIWindowScene else { return }
        let window = UIWindow(windowScene: windowScene)
        window.rootViewController = editor
        window.makeKeyAndVisible()
        self.window = window
        editor.receive(connectionOptions.urlContexts.map { $0.url })
    }

    func scene(_ scene: UIScene, openURLContexts URLContexts: Set<UIOpenURLContext>) {
        editor.receive(URLContexts.map { $0.url })
    }
}
