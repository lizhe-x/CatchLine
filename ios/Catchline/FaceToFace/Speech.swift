@preconcurrency import AVFoundation
import Foundation
import UIKit

/// Audio the speech engines produce and the player plays: 24 kHz mono
/// little-endian Int16 PCM (Soniox TTS's `pcm_s16le` at 24 kHz).
nonisolated enum SpeechAudioFormat {
    static let sampleRate = 24_000.0
    static let pcm = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: sampleRate, channels: 1, interleaved: true)!
}

/// Turns text into speech for face-to-face mode (F2F-04/05). Two
/// implementations so the choice can be switched: Soniox streaming TTS
/// (natural voices, needs the network and a key from our backend) and the
/// system `AVSpeechSynthesizer` (free, on-device, plainer voice).
@MainActor
protocol SpeechEngine: AnyObject {
    var kind: SpeechEngineKind { get }
    /// Get ready for an upcoming sentence (fetch a key and connect / load a voice).
    func prepare(language: String)
    /// Streams the sentence as `SpeechAudioFormat` chunks.
    func synthesize(_ text: String, language: String) -> AsyncThrowingStream<Data, Error>
}

nonisolated enum SpeechEngineKind: String, CaseIterable, Identifiable, Sendable {
    case soniox
    case system
    var id: String { rawValue }
}

nonisolated struct SpeechError: LocalizedError {
    let message: String
    var errorDescription: String? { message }
}

// MARK: - Soniox

/// Soniox real-time TTS over WebSocket.
/// https://docs.soniox.com/api-reference/tts/websocket-api
///
/// Each sentence needs its own single-use key (`POST /api/tts-key`). To cut
/// the wait after release, `prepare()` fetches a key and connects while the
/// finger is still down; measured from a Mac on 2026-12-06, first audio then
/// arrives ~0.3 s after the text is sent (~0.55 s if connecting cold, plus
/// the backend round trip).
@MainActor
final class SonioxSpeechEngine: SpeechEngine {
    let kind = SpeechEngineKind.soniox
    private let fetchKey: () async throws -> String
    private var prepared: (task: Task<URLSessionWebSocketTask, Error>, at: Date)?
    /// A connection idle longer than this may have been closed by the server.
    private static let preparedLifetime: TimeInterval = 15

    init(fetchKey: @escaping () async throws -> String) {
        self.fetchKey = fetchKey
    }

    func prepare(language: String) {
        if let prepared, Date.now.timeIntervalSince(prepared.at) < Self.preparedLifetime { return }
        discardPrepared()
        let fetchKey = fetchKey
        prepared = (Task { try await Self.connect(key: try await fetchKey()) }, .now)
    }

    func synthesize(_ text: String, language: String) -> AsyncThrowingStream<Data, Error> {
        let connection: Task<URLSessionWebSocketTask, Error>
        if let prepared, Date.now.timeIntervalSince(prepared.at) < Self.preparedLifetime {
            connection = prepared.task
            self.prepared = nil
        } else {
            discardPrepared()
            let fetchKey = fetchKey
            connection = Task { try await Self.connect(key: try await fetchKey()) }
        }
        let voice = Self.voice(for: language)
        return AsyncThrowingStream { continuation in
            let work = Task.detached {
                do {
                    let socket = try await connection.value
                    defer { socket.cancel(with: .normalClosure, reason: nil) }
                    let streamID = "s1"
                    let config: [String: Any] = [
                        "stream_id": streamID, "model": AppConfig.sonioxTTSModel, "language": language, "voice": voice,
                        "audio_format": "pcm_s16le", "sample_rate": Int(SpeechAudioFormat.sampleRate),
                    ]
                    try await socket.send(.string(Self.json(config)))
                    try await socket.send(.string(Self.json(["stream_id": streamID, "text": text, "text_end": true])))
                    while !Task.isCancelled {
                        let message = try await socket.receive()
                        let data: Data
                        switch message {
                        case let .string(s): data = Data(s.utf8)
                        case let .data(d): data = d
                        @unknown default: continue
                        }
                        let reply = try JSONDecoder().decode(TTSReply.self, from: data)
                        if let code = reply.errorCode {
                            throw SpeechError(message: "Soniox TTS \(code): \(reply.errorMessage ?? "")")
                        }
                        if let audio = reply.audio, let pcm = Data(base64Encoded: audio), !pcm.isEmpty {
                            continuation.yield(pcm)
                        }
                        if reply.terminated == true { break }
                    }
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
            continuation.onTermination = { _ in work.cancel() }
        }
    }

    private func discardPrepared() {
        guard let prepared else { return }
        self.prepared = nil
        Task.detached { (try? await prepared.task.value)?.cancel(with: .normalClosure, reason: nil) }
    }

    private nonisolated struct TTSReply: Decodable {
        let audio: String?
        let audioEnd: Bool?
        let terminated: Bool?
        let errorCode: Int?
        let errorMessage: String?
        enum CodingKeys: String, CodingKey {
            case audio, terminated
            case audioEnd = "audio_end", errorCode = "error_code", errorMessage = "error_message"
        }
    }

    private nonisolated static func connect(key: String) async throws -> URLSessionWebSocketTask {
        var request = URLRequest(url: AppConfig.sonioxTTSWebSocketURL)
        request.setValue("Bearer \(key)", forHTTPHeaderField: "Authorization")
        let socket = URLSession.shared.webSocketTask(with: request)
        socket.resume()
        // A ping round trip means the handshake is done: the connection is warm.
        try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
            socket.sendPing { error in
                if let error { continuation.resume(throwing: error) } else { continuation.resume() }
            }
        }
        return socket
    }

    private nonisolated static func json(_ object: [String: Any]) throws -> String {
        String(decoding: try JSONSerialization.data(withJSONObject: object), as: UTF8.self)
    }

    /// Soniox voices speak every language with the same identity
    /// (GET /v1/tts-models, 2026-12-06). A clear, neutral voice by default;
    /// a native-sounding one where Soniox has it.
    static func voice(for language: String) -> String {
        switch language {
        case "es": "Lucia"
        case "ja": "Kenji"
        case "ko": "Mina"
        default: "Grace"
        }
    }
}

// MARK: - System

/// `AVSpeechSynthesizer`, rendered to buffers (not spoken directly) so it
/// goes through the same player, cache and loudspeaker route as Soniox.
///
/// What's slow is loading a voice, and every synthesizer loads its own. First
/// audio on an iPhone 11 Pro Max (2026-12-09) from a new synthesizer, however
/// recently the voice was used: Spanish 0.7 s, Chinese 1.0, Korean 1.3,
/// English 1.4, German and Japanese 2.4. From one that has spoken it before:
/// 0.03–0.11 s, also after a minute of silence. So synthesizers are kept and
/// used again, and `prepare()` loads the voice ahead of the first sentence.
@MainActor
final class SystemSpeechEngine: SpeechEngine {
    let kind = SpeechEngineKind.system

    /// A synthesizer renders one sentence at a time (a second `write` doesn't
    /// queue, it cuts the first one off): sentences that overlap get one
    /// each, so none can cut off, block or cancel another.
    private final class Worker {
        let synthesizer: VoiceSynthesizer
        /// Languages whose voice it has loaded, or is loading.
        var loaded: Set<String> = []
        /// Languages it has finished a sentence in.
        var spoken: Set<String> = []
        init(_ synthesizer: VoiceSynthesizer) { self.synthesizer = synthesizer }
    }

    /// Not rendering a sentence (a voice may still be loading: a sentence can
    /// take it then too, and waits only for the rest of the loading).
    private var ready: [Worker] = []
    private static let maxReady = 2

    private let makeSynthesizer: () -> VoiceSynthesizer
    private let findVoice: @Sendable (String) -> AVSpeechSynthesisVoice?
    /// Going through the installed voices takes 110–160 ms: once per
    /// language, off the main thread.
    private var voices: [String: Task<AVSpeechSynthesisVoice?, Never>] = [:]

    /// No first buffer by then: the system voice isn't coming.
    var firstBufferTimeout: Duration = .seconds(3)
    /// The same for a synthesizer that has spoken this language before (it
    /// takes < 0.2 s): something happened to it; a new one gets the sentence.
    var knownVoiceTimeout: Duration = .seconds(1)
    /// Audio stopped arriving and no end marker: treat the sentence as done.
    var endTimeout: Duration = .seconds(2)

    init(makeSynthesizer: @escaping () -> VoiceSynthesizer = { AVSpeechSynthesizer() },
         findVoice: @escaping @Sendable (String) -> AVSpeechSynthesisVoice? = { SystemSpeechEngine.voice(for: $0) }) {
        self.makeSynthesizer = makeSynthesizer
        self.findVoice = findVoice
        // iOS may end its speech service while the app is in the background:
        // start afresh afterwards (the next press loads the voice again).
        _ = NotificationCenter.default.addObserver(
            forName: UIApplication.didEnterBackgroundNotification, object: nil, queue: .main
        ) { [weak self] _ in
            MainActor.assumeIsolated { self?.ready = [] }
        }
    }

    func prepare(language: String) {
        guard !ready.contains(where: { $0.loaded.contains(language) }) else { return }
        let worker = ready.popLast() ?? Worker(makeSynthesizer())
        worker.loaded.insert(language)
        ready.append(worker)
        let lookup = voice(for: language)
        Task {
            let voice = await lookup.value
            // Taken by a sentence meanwhile: that loads the voice itself.
            guard ready.contains(where: { $0 === worker }) else { return }
            // Nobody hears this; the real sentence cuts it off.
            worker.synthesizer.write(Self.warmUpText(for: language), voice: voice) { _ in }
        }
    }

    /// A real sentence in the language, if the app has one: the more a
    /// synthesizer has said, the sooner it starts. Its first sentence after a
    /// number took 270 ms (Spanish) to 960 ms (German), after this 60–150 ms.
    nonisolated static func warmUpText(for code: String) -> String {
        let sentence = "Hold the bar while you speak. When you let go, it’s read aloud to them in their language."
        if code == "en" { return sentence }
        let localization = ["zh": "zh-Hans", "pt": "pt-BR"][code] ?? code
        guard let path = Bundle.main.path(forResource: localization, ofType: "lproj"), let bundle = Bundle(path: path) else { return "1" }
        return bundle.localizedString(forKey: sentence, value: "1", table: nil)
    }

    func synthesize(_ text: String, language: String) -> AsyncThrowingStream<Data, Error> {
        let lookup = voice(for: language)
        let first = take(for: language)
        return AsyncThrowingStream { continuation in
            let work = Task { @MainActor [self] in
                let voice = await lookup.value
                if Task.isCancelled { return giveBack(first) }
                var worker = first
                while true {
                    let known = worker.spoken.contains(language)
                    switch await render(text, voice, on: worker, firstBuffer: known ? knownVoiceTimeout : firstBufferTimeout, into: continuation) {
                    case .finished:
                        worker.loaded.insert(language)
                        worker.spoken.insert(language)
                        giveBack(worker)
                        return continuation.finish()
                    case .stalled:
                        return continuation.finish() // what came is the sentence; this synthesizer isn't used again
                    case .silent where known:
                        print("[speech] no sound from a synthesizer that worked before; trying a new one")
                        worker = Worker(makeSynthesizer())
                    case .silent:
                        return continuation.finish(throwing: SpeechError(message: "System voice for \(language) did not start"))
                    case .cancelled:
                        return worker.synthesizer.stop() // only this sentence's own synthesizer
                    }
                }
            }
            continuation.onTermination = { reason in
                if case .cancelled = reason { work.cancel() }
            }
        }
    }

    private enum Outcome { case finished, stalled, silent, cancelled }

    /// One try at a sentence. Never waits for a write that stalls.
    private func render(_ text: String, _ voice: AVSpeechSynthesisVoice?, on worker: Worker, firstBuffer: Duration,
                        into continuation: AsyncThrowingStream<Data, Error>.Continuation) async -> Outcome {
        let converter = BufferConverter()
        let progress = SpeechProgress()
        worker.synthesizer.write(text, voice: voice) { buffer in
            guard let pcm = buffer as? AVAudioPCMBuffer else { return }
            if pcm.frameLength == 0 {
                progress.finish()
            } else if let data = converter.convert(pcm) {
                progress.chunk { continuation.yield(data) }
            }
        }
        let clock = ContinuousClock()
        let began = clock.now
        while !Task.isCancelled {
            switch progress.state {
            case .done:
                return .finished
            case .waiting where clock.now - began >= firstBuffer:
                progress.finish() // whatever still comes is too late
                return .silent
            case let .streaming(last) where clock.now - last >= endTimeout:
                progress.finish()
                return .stalled
            default:
                try? await Task.sleep(for: .milliseconds(20))
            }
        }
        progress.finish()
        return .cancelled
    }

    private func take(for language: String) -> Worker {
        guard let i = ready.lastIndex(where: { $0.loaded.contains(language) }) ?? ready.indices.last else {
            return Worker(makeSynthesizer())
        }
        return ready.remove(at: i)
    }

    private func giveBack(_ worker: Worker) {
        ready.append(worker)
        if ready.count > Self.maxReady { ready.removeFirst() }
    }

    private func voice(for language: String) -> Task<AVSpeechSynthesisVoice?, Never> {
        if let lookup = voices[language] { return lookup }
        let findVoice = findVoice
        let lookup = Task.detached(priority: .userInitiated) { findVoice(language) }
        voices[language] = lookup
        return lookup
    }

    /// The best installed voice for a Soniox language code, preferring the
    /// user's region ("es" in Mexico → es-MX) and higher quality.
    nonisolated static func voice(for code: String) -> AVSpeechSynthesisVoice? {
        let wanted = code == "no" ? ["nb", "no"] : code == "tl" ? ["fil", "tl"] : code == "he" ? ["he", "iw"] : [code]
        let voices = AVSpeechSynthesisVoice.speechVoices().filter { voice in
            wanted.contains { voice.language == $0 || voice.language.hasPrefix($0 + "-") }
        }
        let region = Locale.current.region?.identifier
        return voices.max { a, b in
            let ra = a.language.hasSuffix("-\(region ?? "")") ? 1 : 0
            let rb = b.language.hasSuffix("-\(region ?? "")") ? 1 : 0
            return (ra, a.quality.rawValue) < (rb, b.quality.rawValue)
        } ?? AVSpeechSynthesisVoice(language: code)
    }
}

/// What `SystemSpeechEngine` uses of `AVSpeechSynthesizer` (a fake in tests).
@MainActor
protocol VoiceSynthesizer: AnyObject {
    /// Renders `text`: its audio in pieces, then an empty buffer. Another
    /// call before that cuts this one off.
    func write(_ text: String, voice: AVSpeechSynthesisVoice?, buffer: @escaping @Sendable (AVAudioBuffer) -> Void)
    func stop()
}

extension AVSpeechSynthesizer: VoiceSynthesizer {
    func write(_ text: String, voice: AVSpeechSynthesisVoice?, buffer: @escaping @Sendable (AVAudioBuffer) -> Void) {
        let utterance = AVSpeechUtterance(string: text)
        utterance.voice = voice
        write(utterance, toBufferCallback: buffer)
    }

    func stop() {
        stopSpeaking(at: .immediate)
    }
}

/// Where one sentence's rendering is (callbacks may arrive on any thread; the
/// engine reads on the main actor).
nonisolated final class SpeechProgress: @unchecked Sendable {
    enum State { case waiting, streaming(last: ContinuousClock.Instant), done }
    private let lock = NSLock()
    private var _state = State.waiting

    var state: State { lock.withLock { _state } }

    /// Runs `deliver` unless the sentence already ended.
    func chunk(_ deliver: () -> Void) {
        let open = lock.withLock { () -> Bool in
            if case .done = _state { return false }
            _state = .streaming(last: .now)
            return true
        }
        if open { deliver() }
    }

    /// The end marker, or the engine gave up: nothing is delivered after this.
    func finish() {
        lock.withLock { _state = .done }
    }
}

/// Converts whatever `AVSpeechSynthesizer` hands out into `SpeechAudioFormat`.
nonisolated final class BufferConverter: @unchecked Sendable {
    private var converter: AVAudioConverter?

    func convert(_ buffer: AVAudioPCMBuffer) -> Data? {
        if converter == nil || converter?.inputFormat != buffer.format {
            converter = AVAudioConverter(from: buffer.format, to: SpeechAudioFormat.pcm)
        }
        guard let converter else { return nil }
        let ratio = SpeechAudioFormat.sampleRate / buffer.format.sampleRate
        let capacity = AVAudioFrameCount(Double(buffer.frameLength) * ratio) + 64
        guard let out = AVAudioPCMBuffer(pcmFormat: SpeechAudioFormat.pcm, frameCapacity: capacity) else { return nil }
        var consumed = false
        var error: NSError?
        converter.convert(to: out, error: &error) { _, status in
            if consumed {
                status.pointee = .noDataNow
                return nil
            }
            consumed = true
            status.pointee = .haveData
            return buffer
        }
        guard error == nil, out.frameLength > 0, let samples = out.int16ChannelData else { return nil }
        return Data(bytes: samples[0], count: Int(out.frameLength) * 2)
    }
}

// MARK: - Choice and fallback

/// Uses `primary`; if it fails before producing any sound (no key, network,
/// backend not deployed yet), the same sentence goes to `backup`.
@MainActor
final class FallbackSpeechEngine: SpeechEngine {
    let primary: SpeechEngine
    let backup: SpeechEngine
    var kind: SpeechEngineKind { primary.kind }
    /// The engine that produced the last sentence (for measurements).
    private(set) var lastUsed: SpeechEngineKind?

    init(primary: SpeechEngine, backup: SpeechEngine) {
        self.primary = primary
        self.backup = backup
    }

    func prepare(language: String) {
        primary.prepare(language: language)
        backup.prepare(language: language)
    }

    /// No sound from the primary by then (no key, slow network): use the backup.
    var primaryTimeout: Duration = .milliseconds(2500)

    func synthesize(_ text: String, language: String) -> AsyncThrowingStream<Data, Error> {
        let first = primary.synthesize(text, language: language)
        let backup = backup
        let primaryKind = primary.kind
        let timeout = primaryTimeout
        return AsyncThrowingStream { continuation in
            let work = Task { @MainActor [weak self] in
                let produced = Flag()
                let primaryRun = Task { @MainActor () -> Error? in
                    do {
                        for try await chunk in first {
                            produced.value = true
                            continuation.yield(chunk)
                        }
                        return nil
                    } catch {
                        return error
                    }
                }
                let deadline = Task { @MainActor in
                    try? await Task.sleep(for: timeout)
                    if !produced.value { primaryRun.cancel() }
                }
                let error = await withTaskCancellationHandler {
                    await primaryRun.value
                } onCancel: {
                    primaryRun.cancel()
                }
                deadline.cancel()
                if Task.isCancelled { return continuation.finish() }
                if produced.value {
                    self?.lastUsed = primaryKind
                    if let error { continuation.finish(throwing: error) } else { continuation.finish() }
                    return
                }
                // Nothing from the primary (error, timeout or silence): same sentence, backup voice.
                print("[speech] \(error?.localizedDescription ?? "no audio in time"); using the system voice")
                self?.lastUsed = backup.kind
                do {
                    for try await chunk in backup.synthesize(text, language: language) { continuation.yield(chunk) }
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
            continuation.onTermination = { _ in work.cancel() }
        }
    }
}

@MainActor
private final class Flag {
    var value = false
}
