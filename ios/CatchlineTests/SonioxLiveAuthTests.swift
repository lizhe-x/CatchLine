import AVFoundation
import Foundation
import Testing
@testable import Catchline

/// Live check that URLSession really sends the Authorization header on the
/// WebSocket upgrade (Apple lists Authorization among headers the loading
/// system may manage itself). Runs only when a temporary key is passed in:
///   TEST_RUNNER_SONIOX_TEMP_KEY=<temporary key> xcodebuild test …
/// Mint it as the backend does (usage_type transcribe_websocket, single use).
/// Without the variable the test is skipped, so CI and normal runs stay offline.
@MainActor
struct SonioxLiveAuthTests {
    nonisolated static let key = ProcessInfo.processInfo.environment["SONIOX_TEMP_KEY"]

    @Test(.enabled(if: key != nil, "set TEST_RUNNER_SONIOX_TEMP_KEY to run"))
    func headerOnlyAuthStreamsCaptions() async throws {
        let stream = SonioxStream(apiKey: try #require(Self.key))
        var config = CaptionSettings(sourceLang: "auto", targetLang: "zh", terms: "", background: "").faceToFaceConfig(theirs: "es")
        config.languageHints = ["zh", "es"]
        #expect(config.isTwoWay)
        try await stream.open(config: config)

        // 3 s of a 440 Hz tone, then silence: enough for the server to accept
        // and answer; any reply without an error proves the key was accepted.
        let receiver = Task { () -> String in
            var seen = "no reply"
            do {
                while true {
                    let response = try await stream.receive()
                    seen = "reply (\(response.tokens?.count ?? 0) tokens)"
                    if response.finished == true { return "finished" }
                }
            } catch let error as SonioxServerError {
                return "server error \(error.code): \(error.message)"
            } catch {
                return seen == "no reply" ? "socket error: \(error)" : seen
            }
        }
        let samples = (0..<16_000).map { i in Int16(8000 * sin(Double(i) * 2 * .pi * 440 / 16_000)) }
        let chunk = samples.withUnsafeBufferPointer { Data(buffer: $0) }
        for _ in 0..<3 { try await stream.send(audio: chunk) }
        try await stream.send(audio: Data(count: 32_000))
        await stream.finish()
        let outcome = await receiver.value
        print("LIVE header auth:", outcome)
        #expect(outcome == "finished")
        stream.close()
    }
}
