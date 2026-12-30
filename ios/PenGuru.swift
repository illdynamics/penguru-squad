import UIKit
import WebKit
#if canImport(FoundationModels)
import FoundationModels
#endif

@main
final class AppDelegate: UIResponder, UIApplicationDelegate, WKScriptMessageHandlerWithReply, WKNavigationDelegate {
    var window: UIWindow?
    private let models = LocalModels()
    private let mic = LocalVoice()
    private var generation: Task<Void, Never>?
    func applicationDidEnterBackground(_ application: UIApplication) { mic.stop() }
    private var running = false
    func application(_ application: UIApplication, didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "generate")
        for name in ["microphone", "shareText", "cancel", "importModel", "downloadModel", "removeModel", "preferences"] {
            config.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: name)
        }
        let browser = WKWebView(frame: .zero, configuration: config)
        browser.navigationDelegate = self
        let controller = UIViewController()
        controller.view = browser
        let screen = UIWindow(frame: UIScreen.main.bounds)
        screen.rootViewController = controller
        window = screen
        screen.makeKeyAndVisible()
        guard let page = Bundle.main.url(forResource: "portable", withExtension: "html") else { return false }
        browser.loadFileURL(page, allowingReadAccessTo: page)
        return true
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        let page = Bundle.main.url(forResource: "portable", withExtension: "html")
        decisionHandler(action.request.url?.standardizedFileURL == page?.standardizedFileURL ? .allow : .cancel)
    }

    func userContentController(_ userContentController: WKUserContentController,
        didReceive message: WKScriptMessage, replyHandler: @escaping (Any?, String?) -> Void) {
        guard message.frameInfo.isMainFrame else { replyHandler(nil, "Main frame required"); return }
        if message.name == "microphone" {
            if message.body as? String == "stop" { mic.stop(); replyHandler(true, nil) }
            else if message.body as? String == "start" { mic.start(replyHandler) }
            else { replyHandler(nil, "Invalid microphone command") }
            return
        }
        if message.name == "preferences" {
            let defaults = UserDefaults.standard
            if let values = message.body as? [String:String] {
                let allowed = ["mode","engine","slot","rate","pitch","talk"]
                defaults.set(values.filter { allowed.contains($0.key) && $0.value.count <= 32 }, forKey:"settings")
            }
            replyHandler(defaults.dictionary(forKey:"settings") ?? [:], nil)
            return
        }
        if message.name == "removeModel", let key = message.body as? String,
           let owner = window?.rootViewController, owner.presentedViewController == nil {
            let alert = UIAlertController(title:"Remove installed model?", message:key, preferredStyle:.alert)
            alert.addAction(UIAlertAction(title:"Cancel",style:.cancel) { _ in replyHandler(false,nil) })
            alert.addAction(UIAlertAction(title:"Remove",style:.destructive) { _ in
                do { try self.models.remove(key); replyHandler(true,nil) }
                catch { replyHandler(nil,error.localizedDescription) }
            })
            owner.present(alert, animated:true)
            return
        }
        if message.name == "downloadModel", let fields = message.body as? [String:Any],
           let slot = fields["slot"] as? String, let revision = fields["revision"] as? String,
           let accepted = fields["accepted"] as? NSNumber, CFGetTypeID(accepted) == CFBooleanGetTypeID(), accepted.boolValue {
            models.download(slot,revision,replyHandler)
            return
        }
        if message.name == "importModel", let key = message.body as? String,
           let owner = window?.rootViewController {
            models.pick(key, owner, replyHandler)
            return
        }
        if message.name == "cancel" { models.cancel(); generation?.cancel(); replyHandler(true, nil); return }
        if message.name == "shareText", let text = message.body as? String,
           let controller = window?.rootViewController {
            let sheet = UIActivityViewController(activityItems: [text], applicationActivities: nil)
            sheet.popoverPresentationController?.sourceView = controller.view
            controller.present(sheet, animated: true)
            replyHandler(true, nil)
            return
        }
        guard message.name == "generate",
              let fields = message.body as? [String:String],
              let text = fields["text"], !text.isEmpty, text.count <= 8000,
              let bird = fields["bird"], ["ChatBird","CodeBird"].contains(bird), !running, !models.busy, let ticket = fields["ticket"] else {
            replyHandler(nil, "Busy or invalid message"); return
        }
        if let engine = fields["engine"], engine == "small" || engine == "pair" {
            models.generate(engine == "small" ? "small" : bird, text, update: { [weak browser = message.webView] partial in
                browser?.callAsyncJavaScript("window.showPartial(ticket, text)",
                    arguments:["ticket":ticket, "text":partial], in:nil, in:.page, completionHandler:nil)
            }, replyHandler)
            return
        }
        #if canImport(FoundationModels)
        if #available(iOS 26.0, *), case .available = SystemLanguageModel.default.availability {
            running = true
            generation = Task { @MainActor in
                defer { self.running = false }
                do {
                    let session = LanguageModelSession(instructions: "You are PenGuru, a local \(bird) assistant. Do not claim to execute actions.")
                    let reply = try await session.respond(to: text)
                    try Task.checkCancellation()
                    replyHandler(reply.content, nil)
                } catch { replyHandler(nil, error.localizedDescription) }
            }
            return
        }
        #endif
        replyHandler(nil,"Apple's on-device model is unavailable. Select Built-in rules.")
    }
}
