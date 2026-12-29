import AVFoundation
import Speech

/// One foreground utterance. A late permission or recognition callback cannot reopen capture.
@MainActor
final class LocalVoice {
    private let audio = AVAudioEngine()
    private var task: SFSpeechRecognitionTask?
    private var recognition: SFSpeechRecognizer?
    private var input: SFSpeechAudioBufferRecognitionRequest?
    private var reply: ((Any?, String?) -> Void)?
    private var installed = false
    private var active = false
    private var serial = 0
    private var endpoint: Timer?
    private var deadline: Timer?
    private var transcript = ""

    func stop(_ text: String? = nil, error: String? = "Listening stopped") {
        serial += 1
        endpoint?.invalidate()
        deadline?.invalidate()
        audio.stop()
        if installed { audio.inputNode.removeTap(onBus: 0); installed = false }
        input?.endAudio()
        task?.cancel()
        task = nil
        input = nil
        recognition = nil
        if active {
            try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
            active = false
        }
        let callback = reply
        reply = nil
        callback?(text, error)
    }

    func start(_ callback: @escaping (Any?, String?) -> Void) {
        guard reply == nil else { callback(nil, "Microphone busy"); return }
        serial += 1
        let ticket = serial
        reply = callback
        transcript = ""
        SFSpeechRecognizer.requestAuthorization { status in
            DispatchQueue.main.async {
                guard ticket == self.serial else { return }
                guard status == .authorized else { self.stop(error: "Speech permission required"); return }
                AVAudioSession.sharedInstance().requestRecordPermission { allowed in
                    DispatchQueue.main.async {
                        guard ticket == self.serial else { return }
                        guard allowed else { self.stop(error: "Microphone permission required"); return }
                        self.record(ticket)
                    }
                }
            }
        }
    }

    private func record(_ ticket: Int) {
        guard let recognizer = SFSpeechRecognizer(locale: Locale(identifier: "en-US")),
              recognizer.supportsOnDeviceRecognition, recognizer.isAvailable else {
            stop(error: "On-device English recognition unavailable"); return
        }
        do {
            recognition = recognizer
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(.playAndRecord, mode: .measurement, options: .defaultToSpeaker)
            try session.setActive(true)
            active = true
            let request = SFSpeechAudioBufferRecognitionRequest()
            request.requiresOnDeviceRecognition = true
            request.shouldReportPartialResults = true
            input = request
            let node = audio.inputNode
            let format = node.outputFormat(forBus: 0)
            guard format.sampleRate > 0, format.channelCount > 0 else {
                stop(error: "No microphone input"); return
            }
            node.installTap(onBus: 0, bufferSize: 1024, format: format) { buffer, _ in
                request.append(buffer)
            }
            installed = true
            try audio.start()
            deadline = Timer.scheduledTimer(withTimeInterval: 25, repeats: false) { _ in
                DispatchQueue.main.async {
                    if ticket == self.serial { self.stop(error: "Listening timed out") }
                }
            }
            task = recognizer.recognitionTask(with: request) { result, error in
                DispatchQueue.main.async {
                    guard ticket == self.serial else { return }
                    if let error = error { self.stop(error: error.localizedDescription); return }
                    guard let result = result else { return }
                    self.transcript = result.bestTranscription.formattedString
                    if result.isFinal { self.stop(self.transcript, error: nil); return }
                    self.endpoint?.invalidate()
                    self.endpoint = Timer.scheduledTimer(withTimeInterval: 1.3, repeats: false) { _ in
                        DispatchQueue.main.async {
                            if ticket == self.serial { self.stop(self.transcript, error: nil) }
                        }
                    }
                }
            }
        } catch { stop(error: error.localizedDescription) }
    }
}
