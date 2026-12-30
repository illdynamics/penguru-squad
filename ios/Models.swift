import UIKit
import CryptoKit
import UniformTypeIdentifiers
import os

private let catalog: [String:(Int64,String)] = [
    "small":(105454432,"2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d"),
    "ChatBird":(2778282752,"8827d0e2850e47cb78fe13bdb583618be9c07dab1f20149c0918e5c399a3733c"),
    "CodeBird":(2783446304,"dec96e8cf2e11b613bb46513dec485377f9ca5a351e71712ee0e244f287c6790")
]

private struct ModelError: LocalizedError {
    let reason: String
    init(_ reason: String) { self.reason = reason }
    var errorDescription: String? { reason }
}

private func weights(_ key: String, from source: URL? = nil) throws -> URL {
    guard let (size,digest) = catalog[key] else { throw ModelError("Unknown model") }
    let fm = FileManager.default
    var folder = try fm.url(for:.applicationSupportDirectory, in:.userDomainMask,
                            appropriateFor:nil, create:true).appendingPathComponent("Models")
    try fm.createDirectory(at:folder, withIntermediateDirectories:true)
    var flags = URLResourceValues()
    flags.isExcludedFromBackup = true
    try folder.setResourceValues(flags)
    let target = folder.appendingPathComponent(digest+".gguf")
    let staged = folder.appendingPathComponent(UUID().uuidString)
    defer { try? fm.removeItem(at:staged) }
    if let url = source {
        let granted = url.startAccessingSecurityScopedResource()
        defer { if granted { url.stopAccessingSecurityScopedResource() } }
        let info = try url.resourceValues(forKeys:[.fileSizeKey,.isRegularFileKey,.isSymbolicLinkKey])
        guard info.isRegularFile == true, info.isSymbolicLink != true, info.fileSize == Int(size)
        else { throw ModelError("Select the exact GGUF file and revision") }
        try fm.copyItem(at:url,to:staged)
    }
    let file = try FileHandle(forReadingFrom:source == nil ? target : staged)
    defer { try? file.close() }
    var sum = SHA256()
    var total: Int64 = 0
    while let chunk = try file.read(upToCount:1048576), !chunk.isEmpty {
        try Task.checkCancellation()
        total += Int64(chunk.count)
        guard total <= size else { throw ModelError("Wrong model size") }
        sum.update(data:chunk)
    }
    guard total == size, sum.finalize().map({String(format:"%02x",$0)}).joined() == digest
    else { throw ModelError("Model verification failed") }
    try Task.checkCancellation()
    if source != nil {
        if fm.fileExists(atPath:target.path) { _ = try fm.replaceItemAt(target,withItemAt:staged) }
        else { try fm.moveItem(at:staged,to:target) }
    }
    return target
}

// The C callback runs synchronously on the generation task. Copy complete
// UTF-8 prefixes before the engine reuses its output buffer.
private final class StreamSink: @unchecked Sendable {
    let update: @MainActor @Sendable (String) -> Void
    init(_ update: @escaping @MainActor @Sendable (String) -> Void) { self.update = update }
}

@MainActor
final class LocalModels: NSObject, UIDocumentPickerDelegate {
    private var completion: ((Any?,String?) -> Void)?
    var busy: Bool { completion != nil }
    func remove(_ key: String) throws {
        guard !busy, let (_, digest) = catalog[key] else { throw ModelError("Busy or unknown model") }
        let folder = try FileManager.default.url(for:.applicationSupportDirectory, in:.userDomainMask,
                                                appropriateFor:nil, create:false)
        try FileManager.default.removeItem(at:folder.appendingPathComponent("Models/"+digest+".gguf"))
    }
    private var slot = ""
    private var work: Task<String,Error>?
    func pick(_ key: String, _ owner: UIViewController, _ reply: @escaping (Any?,String?) -> Void) {
        guard catalog[key] != nil, completion == nil, owner.presentedViewController == nil
        else { reply(nil,"Busy or invalid model"); return }
        completion = reply
        slot = key
        let picker = UIDocumentPickerViewController(forOpeningContentTypes:[.data])
        picker.delegate = self
        owner.present(picker,animated:true)
    }
    func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
        completion?(nil,"Import cancelled")
        completion = nil
    }
    func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        guard let url = urls.first else { documentPickerWasCancelled(controller); return }
        let key = slot
        run {
            _ = try weights(key,from:url)
            return "Verified"
        }
    }
    private var transfer: Task<Void,Never>?
    func download(_ key:String, _ revision:String, _ reply:@escaping (Any?,String?) -> Void) {
        guard completion == nil, catalog[key] != nil,
              let file = Bundle.main.url(forResource:"models",withExtension:"json"),
              let data = try? Data(contentsOf:file),
              let sources = try? JSONDecoder().decode([String:String].self,from:data),
              let source = sources[key], source.contains("/resolve/"+revision+"/"),
              let url = URL(string:"https://huggingface.co/"+source)
        else { reply(nil,"Busy or invalid revision"); return }
        completion = reply
        transfer = Task {
            defer { self.transfer = nil; self.completion = nil; self.work = nil }
            do {
                let session = URLSession(configuration:.ephemeral)
                defer { session.invalidateAndCancel() }
                let (temp,response) = try await session.download(from:url)
                defer { try? FileManager.default.removeItem(at:temp) }
                guard let http = response as? HTTPURLResponse, http.statusCode == 200,
                      response.url?.scheme == "https" else { throw ModelError("Download failed") }
                try Task.checkCancellation()
                let check = Task.detached(priority:.utility) { () throws -> String in
                    _ = try weights(key,from:temp)
                    return "Verified"
                }
                self.work = check
                let result = try await check.value
                reply(result,nil)
            } catch { reply(nil,error.localizedDescription) }
        }
    }
    func cancel() { transfer?.cancel(); work?.cancel(); pg_cancel() }
    private func run(_ action: @escaping @Sendable () throws -> String) {
        let job = Task.detached(priority:.userInitiated, operation:action)
        work = job
        Task {
            defer { self.work = nil; self.completion = nil }
            do { let text = try await job.value; self.completion?(text,nil) }
            catch { self.completion?(nil,error.localizedDescription) }
        }
    }
    func generate(_ key:String, _ prompt:String,
                  update: @escaping @MainActor @Sendable (String) -> Void, _ reply:@escaping (Any?,String?) -> Void) {
        guard completion == nil, let (size,_) = catalog[key], !prompt.utf8.contains(0)
        else { reply(nil,"Busy or invalid request"); return }
        completion = reply
        run {
            let path = try weights(key).path
            try Task.checkCancellation()
            guard os_proc_available_memory() > Int(size) + 384*1024*1024
            else { throw ModelError("Insufficient memory. Try SmolLM2.") }
            var buffer = [CChar](repeating:0,count:65536)
            let sink = StreamSink(update)
            let count = withExtendedLifetime(sink) {
                pg_stream(path,prompt,key == "ChatBird" ? 1 : 0,&buffer,65536, { bytes, length, context in
                    guard let bytes, let context,
                          let text = String(data:Data(bytes:bytes, count:Int(length)), encoding:.utf8)
                    else { return }
                    let callback = Unmanaged<StreamSink>.fromOpaque(context).takeUnretainedValue().update
                    Task { @MainActor in callback(text) }
                }, Unmanaged.passUnretained(sink).toOpaque())
            }
            try Task.checkCancellation()
            guard count > 0 else { throw ModelError(count == -5 ? "Shorten the prompt" : "Generation failed") }
            return String(decoding:buffer.prefix(Int(count)).map { UInt8(bitPattern:$0) },as:UTF8.self)
        }
    }
}
