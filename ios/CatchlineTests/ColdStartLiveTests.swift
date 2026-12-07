import Foundation
import Testing
@testable import Catchline

/// Live measurement of a cold first hold (no session yet): the real
/// Captioner, real Soniox through the local Vite mock, the system voice.
/// Audio comes from a file (the simulator has no usable microphone here), so
/// it measures the app's own start path, not the iPhone microphone's warm-up.
/// Runs only with TEST_RUNNER_CATCHLINE_LIVE_AUDIO=/path/to/file.wav and the
/// mock on http://localhost:5173 (`npm run dev` in web/, with the .env key).
@MainActor
struct ColdStartLiveTests {
    nonisolated static let audio = ProcessInfo.processInfo.environment["CATCHLINE_LIVE_AUDIO"]

    @Test(.enabled(if: audio != nil, "set TEST_RUNNER_CATCHLINE_LIVE_AUDIO to run"))
    func coldFirstHold() async throws {
        let defaults = UserDefaults.standard
        defaults.set(true, forKey: "CatchlineLocalMock")
        defaults.set(Self.audio, forKey: "CatchlineAudioFile")
        defaults.set("zh", forKey: Prefs.targetLang)
        defaults.set("es", forKey: Prefs.sourceLang)
        defaults.set(true, forKey: Prefs.faceToFaceHintShown)
        defer {
            defaults.removeObject(forKey: "CatchlineLocalMock")
            defaults.removeObject(forKey: "CatchlineAudioFile")
        }
        let output = FakeOutput()
        let captioner = Captioner(api: APIClient())
        let f2f = FaceToFace(captioner: captioner, player: SpeechPlayer(output: output), api: nil, defaults: defaults)

        let touch = Date.now
        f2f.press() // the file's question starts with the capture
        for _ in 0..<40 where !captioner.isRunning { try await Task.sleep(for: .milliseconds(25)) }
        try await Task.sleep(for: .milliseconds(3300)) // hold through the question
        f2f.release(inside: true)
        let release = Date.now
        for _ in 0..<150 where output.scheduled.isEmpty { try await Task.sleep(for: .milliseconds(100)) }
        let firstSound = Date.now
        let spoken = captioner.transcript.rows.map { "\($0.source) → \($0.target)" }.joined(separator: " | ")

        func ms(_ a: Date?, _ b: Date) -> String { a.map { String(Int($0.timeIntervalSince(b) * 1000)) } ?? "–" }
        print("LIVE cold: touch → first chunk \(ms(captioner.firstChunkAt, touch)) ms, touch → stream live \(ms(captioner.firstLiveAt, touch)) ms, release → first sound \(Int(firstSound.timeIntervalSince(release) * 1000)) ms, touch → first sound \(Int(firstSound.timeIntervalSince(touch) * 1000)) ms")
        print("LIVE cold: rows: \(spoken)")
        print("LIVE cold: notice: \(f2f.notice ?? "none"), engine calls: \(output.scheduled.count) chunks")
        #expect(!output.scheduled.isEmpty)
        await captioner.stop()
    }
}
