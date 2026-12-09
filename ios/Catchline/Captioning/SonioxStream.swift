import Foundation

/// Session config sent as the first WebSocket message. The API key is not
/// part of it: it goes with the connection (`SonioxStream.request`).
/// https://soniox.com/docs/stt/api-reference/websocket-api
nonisolated struct SonioxConfig: Encodable, Equatable, Sendable {
    /// `one_way` translates everything into `targetLanguage`; `two_way`
    /// translates between `languageA` and `languageB` (face-to-face mode).
    struct Translation: Encodable, Equatable, Sendable {
        let type: String
        var targetLanguage: String?
        var languageA: String?
        var languageB: String?

        init(targetLanguage: String) {
            type = "one_way"
            self.targetLanguage = targetLanguage
        }

        init(languageA: String, languageB: String) {
            type = "two_way"
            self.languageA = languageA
            self.languageB = languageB
        }

        var isTwoWay: Bool { type == "two_way" }

        enum CodingKeys: String, CodingKey {
            case type, targetLanguage = "target_language", languageA = "language_a", languageB = "language_b"
        }
    }

    var isTwoWay: Bool { translation?.isTwoWay == true }

    /// Soniox refuses a two-way pair it can't translate with a 400 whose message
    /// reads "Two way translation between … is not supported".
    static func isUnsupportedTwoWay(_ error: SonioxServerError) -> Bool {
        error.code == 400 && error.message.localizedCaseInsensitiveContains("not supported")
            && (error.message.localizedCaseInsensitiveContains("two way") || error.message.localizedCaseInsensitiveContains("two_way")
                || error.message.localizedCaseInsensitiveContains("translation"))
    }

    struct Context: Encodable, Equatable, Sendable {
        var terms: [String]?
        var text: String?
    }

    let model: String
    let audioFormat = StreamAudioFormat.sonioxName
    let sampleRate = Int(StreamAudioFormat.sampleRate)
    let numChannels = 1
    var languageHints: [String]
    let enableEndpointDetection = true
    /// Tags each token with its language (for the "set as listening language" tip).
    let enableLanguageIdentification = true
    /// nil = captions only (listening and target language are the same).
    var translation: Translation?
    let context: Context?

    enum CodingKeys: String, CodingKey {
        case model, audioFormat = "audio_format", sampleRate = "sample_rate"
        case numChannels = "num_channels", languageHints = "language_hints"
        case enableEndpointDetection = "enable_endpoint_detection"
        case enableLanguageIdentification = "enable_language_identification", translation, context
    }
}

nonisolated struct SonioxResponse: Decodable, Sendable {
    let tokens: [SonioxToken]?
    let finished: Bool?
    let errorCode: Int?
    let errorMessage: String?

    enum CodingKeys: String, CodingKey {
        case tokens, finished
        case errorCode = "error_code"
        case errorMessage = "error_message"
    }
}

nonisolated struct SonioxServerError: Error, Equatable, Sendable {
    let code: Int
    let message: String
}

/// What `Captioner` needs of a stream (`SonioxStream`; a fake in tests).
nonisolated protocol CaptionStream: AnyObject, Sendable {
    func open(config: SonioxConfig) async throws
    func send(audio: Data) async throws
    /// Finalizes everything sent so far; the stream keeps going.
    func finalize() async throws
    /// Finalizes everything and ends: `receive` gets the last words, then `finished`.
    func finish() async
    func receive() async throws -> SonioxResponse
    /// At once: whatever waits on the stream throws.
    func close()
}

/// One Soniox real-time stream over `URLSessionWebSocketTask`.
///
/// The socket ignores task cancellation: on a dead or slow connection `open`
/// and `receive` would go on waiting for 20 s and more. Here cancelling the
/// task closes the socket.
nonisolated final class SonioxStream: CaptionStream {
    private let task: URLSessionWebSocketTask

    init(apiKey: String, url: URL = AppConfig.sonioxWebSocketURL) {
        task = URLSession.shared.webSocketTask(with: Self.request(apiKey: apiKey, url: url))
    }

    /// The key travels in the upgrade request. Soniox refuses a connection
    /// that sends it only in the config message from 2027-01-15:
    /// https://docs.soniox.com/authentication/migrate-websocket-authentication
    static func request(apiKey: String, url: URL = AppConfig.sonioxWebSocketURL) -> URLRequest {
        var request = URLRequest(url: url)
        request.setValue("Bearer \(apiKey)", forHTTPHeaderField: "Authorization")
        return request
    }

    func open(config: SonioxConfig) async throws {
        task.resume()
        let json = try JSONEncoder().encode(config)
        #if DEBUG
        SessionRecorder.current?.streamOpened(self, config: json)
        #endif
        try await withTaskCancellationHandler {
            try await task.send(.string(String(decoding: json, as: UTF8.self)))
        } onCancel: {
            close()
        }
    }

    func send(audio: Data) async throws {
        #if DEBUG
        SessionRecorder.current?.sent(audio, on: self)
        #endif
        try await task.send(.data(audio))
    }

    /// Finalizes everything sent so far; the server answers with a `<fin>` token
    /// once those tokens are final, and the stream keeps going.
    func finalize() async throws {
        #if DEBUG
        SessionRecorder.current?.sentControl("finalize", on: self)
        #endif
        try await task.send(.string(#"{"type":"finalize"}"#))
    }

    /// An empty text frame asks the server to finalize everything and finish.
    func finish() async {
        try? await task.send(.string(""))
    }

    /// Next server message. Throws on socket errors and server error replies.
    func receive() async throws -> SonioxResponse {
        while true {
            let message = try await withTaskCancellationHandler {
                try await task.receive()
            } onCancel: {
                close()
            }
            #if DEBUG
            let receivedAt = SessionRecorder.current?.now()
            #endif
            let data: Data
            switch message {
            case let .string(text): data = Data(text.utf8)
            case let .data(bytes): data = bytes
            @unknown default: continue
            }
            #if DEBUG
            if let receivedAt { SessionRecorder.current?.received(data, on: self, at: receivedAt) }
            #endif
            let response = try JSONDecoder().decode(SonioxResponse.self, from: data)
            if let code = response.errorCode {
                throw SonioxServerError(code: code, message: response.errorMessage ?? "Soniox error \(code)")
            }
            return response
        }
    }

    func close() {
        task.cancel(with: .normalClosure, reason: nil)
    }
}
