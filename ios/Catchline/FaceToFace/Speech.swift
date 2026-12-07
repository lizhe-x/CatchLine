@preconcurrency import AVFoundation
import Foundation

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
/// Measured on a Mac (2026-12-06): ~0.5 s to the first buffer the first time
/// a voice is used, ~15 ms after that — hence `prepare()` warms the voice.
@MainActor
final class SystemSpeechEngine: SpeechEngine {
    let kind = SpeechEngineKind.system
    private let synthesizer = AVSpeechSynthesizer()
    private var warmed: Set<String> = []

    /// `speechVoices()` takes ~10 ms each call (more the first time): look up once.
    private var voices: [String: AVSpeechSynthesisVoice?] = [:]

    func prepare(language: String) {
        guard warmed.insert(language).inserted else { return }
        let utterance = AVSpeechUtterance(string: " ")
        utterance.voice = cachedVoice(for: language)
        synthesizer.write(utterance) { _ in }
    }

    private func cachedVoice(for language: String) -> AVSpeechSynthesisVoice? {
        if let voice = voices[language] { return voice }
        let voice = Self.voice(for: language)
        voices[language] = voice
        return voice
    }

    func synthesize(_ text: String, language: String) -> AsyncThrowingStream<Data, Error> {
        let utterance = AVSpeechUtterance(string: text)
        utterance.voice = cachedVoice(for: language)
        let synthesizer = synthesizer
        return AsyncThrowingStream { continuation in
            let converter = BufferConverter()
            synthesizer.write(utterance) { buffer in
                guard let pcm = buffer as? AVAudioPCMBuffer else { return }
                if pcm.frameLength == 0 {
                    continuation.finish()
                    return
                }
                if let data = converter.convert(pcm) { continuation.yield(data) }
            }
            continuation.onTermination = { [weak self] reason in
                if case .cancelled = reason {
                    Task { @MainActor in self?.synthesizer.stopSpeaking(at: .immediate) }
                }
            }
        }
    }

    /// The best installed voice for a Soniox language code, preferring the
    /// user's region ("es" in Mexico → es-MX) and higher quality.
    static func voice(for code: String) -> AVSpeechSynthesisVoice? {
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

    func synthesize(_ text: String, language: String) -> AsyncThrowingStream<Data, Error> {
        let first = primary.synthesize(text, language: language)
        let backup = backup
        return AsyncThrowingStream { continuation in
            let work = Task { @MainActor [weak self] in
                var produced = false
                do {
                    for try await chunk in first {
                        produced = true
                        self?.lastUsed = self?.primary.kind
                        continuation.yield(chunk)
                    }
                    continuation.finish()
                } catch {
                    guard !produced, !Task.isCancelled else {
                        continuation.finish(throwing: error)
                        return
                    }
                    print("[speech] \(error.localizedDescription); using the system voice")
                    self?.lastUsed = backup.kind
                    do {
                        for try await chunk in backup.synthesize(text, language: language) { continuation.yield(chunk) }
                        continuation.finish()
                    } catch {
                        continuation.finish(throwing: error)
                    }
                }
            }
            continuation.onTermination = { _ in work.cancel() }
        }
    }
}
