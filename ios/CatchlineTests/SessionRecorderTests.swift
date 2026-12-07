#if DEBUG
import Foundation
import Testing
@testable import Catchline

/// The Debug-only "record this session" files (ios/Catchline/Debug/SessionRecorder.swift).
/// assets/video/tools/manifest.py reads what these tests write; its own tests cover the rest.
@Suite(.serialized) struct SessionRecorderTests {
    private final class FakeStream {}

    /// 100 ms of 16 kHz audio whose samples all equal `value` (distinct per chunk).
    private func chunk(_ value: Int16) -> Data {
        var samples = [Int16](repeating: value, count: 1600)
        return Data(bytes: &samples, count: samples.count * 2)
    }

    private func lines(_ recorder: SessionRecorder) throws -> [[String: Any]] {
        recorder.flush()
        let text = try String(contentsOf: recorder.folder.appending(path: "session.jsonl"), encoding: .utf8)
        return try text.split(separator: "\n").map {
            try #require(try JSONSerialization.jsonObject(with: Data($0.utf8)) as? [String: Any])
        }
    }

    @Test func recordsAudioStreamsAndMessagesOnOneClock() throws {
        let recorder = try #require(SessionRecorder.begin())
        defer { try? FileManager.default.removeItem(at: recorder.folder) }
        let stream1 = FakeStream(), stream2 = FakeStream()
        let chunks = (1...6).map { chunk(Int16($0)) }

        for c in chunks.prefix(3) { recorder.captured(c) }
        // The real config message: the key goes in the connection's header, not here.
        let realConfig = try JSONEncoder().encode(CaptionSettings(sourceLang: "en", targetLang: "zh", terms: "", background: "").sonioxConfig())
        recorder.streamOpened(stream1, config: realConfig)
        for c in chunks.prefix(3) { recorder.sent(c, on: stream1) } // backlog, then live
        let t = recorder.now()
        recorder.received(Data(#"{"tokens":[{"text":"Hi","start_ms":10,"end_ms":90,"is_final":true}]}"#.utf8), on: stream1, at: t)

        // Reconnect: chunk 4 is dropped (backlog head trimmed), 5 and 6 go to stream 2.
        for c in chunks.suffix(3) { recorder.captured(c) }
        recorder.streamOpened(stream2, config: Data("{}".utf8))
        for c in chunks.suffix(2) { recorder.sent(c, on: stream2) }
        recorder.stop()

        let log = try lines(recorder)
        let types = log.map { $0["type"] as? String ?? "" }
        #expect(types.first == "start")
        #expect(types.filter { $0 == "audio" }.count == 6)
        #expect(types.contains("audio_first"))
        #expect(types.last == "stop")

        let anchors = log.filter { $0["type"] as? String == "stream_audio" }
        #expect(anchors.count == 2) // one per stream: each stream's audio is contiguous
        #expect(anchors.first?["stream"] as? Int == 1)
        #expect(anchors.first?["sample"] as? Int == 0)
        #expect(anchors.last?["stream"] as? Int == 2)
        #expect(anchors.last?["sample"] as? Int == 4 * 1600)
        #expect(anchors.last?["stream_ms"] as? Double == 0)

        let open = try #require(log.first { $0["type"] as? String == "stream_open" })
        let config = open["config"] as? [String: Any]
        #expect(config?["api_key"] == nil)
        #expect(config?["model"] as? String == AppConfig.sonioxModel)

        let message = try #require(log.first { $0["type"] as? String == "message" })
        #expect(message["t_ms"] as? Double == t)
        #expect(message["stream"] as? Int == 1)
        let tokens = (message["response"] as? [String: Any])?["tokens"] as? [[String: Any]]
        #expect(tokens?.first?["end_ms"] as? Int == 90)

        // One monotonic clock through the file.
        let times = log.compactMap { $0["t_ms"] as? Double }
        #expect(times == times.sorted())

        // mic.wav: valid header, every captured sample in order.
        let wav = try Data(contentsOf: recorder.folder.appending(path: "mic.wav"))
        #expect(wav.count == 44 + 6 * 3200)
        #expect(String(decoding: wav.prefix(4), as: UTF8.self) == "RIFF")
        let dataBytes = wav.subdata(in: 40..<44).withUnsafeBytes { $0.loadUnaligned(as: UInt32.self) }
        #expect(dataBytes == 6 * 3200)
        #expect(wav.subdata(in: 44..<(44 + 3200)) == chunks[0])

        let infoData = try Data(contentsOf: recorder.folder.appending(path: "info.json"))
        let info = try JSONSerialization.jsonObject(with: infoData) as? [String: Any]
        #expect(info?["build_configuration"] as? String == "Debug")
    }

    @Test func switchDecidesWhetherASessionIsRecorded() throws {
        let defaults = UserDefaults.standard
        let saved = defaults.object(forKey: SessionRecorder.enabledKey)
        defer { defaults.set(saved, forKey: SessionRecorder.enabledKey) }
        let mic = MicrophoneSource()

        defaults.set(true, forKey: SessionRecorder.enabledKey)
        #expect(SessionRecorder.wrap(mic) is RecordingAudioSource)

        // Switched off: the next session isn't wrapped, and results stop going
        // into the previous recording's folder.
        let recorder = try #require(SessionRecorder.begin())
        defer { try? FileManager.default.removeItem(at: recorder.folder) }
        defaults.set(false, forKey: SessionRecorder.enabledKey)
        #expect(SessionRecorder.wrap(mic) === mic)
        #expect(SessionRecorder.current == nil)
    }

    @Test func zipsAFolderForSharing() throws {
        let recorder = try #require(SessionRecorder.begin())
        defer { try? FileManager.default.removeItem(at: recorder.folder) }
        recorder.captured(chunk(1))
        recorder.flush()
        let zip = try SessionRecordingArchive.zip(recorder.folder)
        defer { try? FileManager.default.removeItem(at: zip) }
        let head = try FileHandle(forReadingFrom: zip).read(upToCount: 2)
        #expect(head == Data("PK".utf8))
    }
}
#endif
