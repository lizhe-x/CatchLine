import Foundation

/// Session config sent as the first WebSocket message. The API key is not
/// part of it: it goes with the connection (`SonioxStream.request`).
/// https://soniox.com/docs/stt/api-reference/websocket-api
nonisolated struct SonioxConfig: Encodable, Sendable {
    struct Translation: Encodable, Sendable {
        let type = "one_way"
        let targetLanguage: String
        enum CodingKeys: String, CodingKey { case type, targetLanguage = "target_language" }
    }

    struct Context: Encodable, Sendable {
        var terms: [String]?
        var text: String?
    }

    let model: String
    let audioFormat = StreamAudioFormat.sonioxName
    let sampleRate = Int(StreamAudioFormat.sampleRate)
    let numChannels = 1
    let languageHints: [String]
    let enableEndpointDetection = true
    /// Tags each token with its language (for the "set as listening language" tip).
    let enableLanguageIdentification = true
    /// nil = captions only (listening and target language are the same).
    let translation: Translation?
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

nonisolated struct SonioxServerError: Error, Sendable {
    let code: Int
    let message: String
}

/// One Soniox real-time stream over `URLSessionWebSocketTask`.
nonisolated final class SonioxStream: Sendable {
    private let task: URLSessionWebSocketTask

    init(apiKey: String) {
        task = URLSession.shared.webSocketTask(with: Self.request(apiKey: apiKey))
    }

    /// The key travels in the upgrade request. Soniox refuses a connection
    /// that sends it only in the config message from 2027-01-15:
    /// https://docs.soniox.com/authentication/migrate-websocket-authentication
    static func request(apiKey: String) -> URLRequest {
        var request = URLRequest(url: AppConfig.sonioxWebSocketURL)
        request.setValue("Bearer \(apiKey)", forHTTPHeaderField: "Authorization")
        return request
    }

    func open(config: SonioxConfig) async throws {
        task.resume()
        let json = try JSONEncoder().encode(config)
        #if DEBUG
        SessionRecorder.current?.streamOpened(self, config: json)
        #endif
        try await task.send(.string(String(decoding: json, as: UTF8.self)))
    }

    func send(audio: Data) async throws {
        #if DEBUG
        SessionRecorder.current?.sent(audio, on: self)
        #endif
        try await task.send(.data(audio))
    }

    /// An empty text frame asks the server to finalize everything and finish.
    func finish() async {
        try? await task.send(.string(""))
    }

    /// Next server message. Throws on socket errors and server error replies.
    func receive() async throws -> SonioxResponse {
        while true {
            let message = try await task.receive()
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
