#if DEBUG
// Debug builds only: none of this file is compiled into Release (App Store) builds.
//
// "Record this session": saves what one captioning session saw, for the promo
// video and the website demo (docs/marketing/video/script.md, section 6.1).
// Each session gets a folder in Documents/SessionRecordings/<yyyyMMdd-HHmmss>/:
//
//   mic.wav        the 16 kHz mono Int16 audio the app captured — the exact
//                  bytes it streams to Soniox, before any silence gating
//   session.jsonl  one JSON object per line, in order (see `Event` below)
//   info.json      device, OS, app version, clock description
//
// One clock for everything: `t_ms` is milliseconds since the session started,
// read from the monotonic host clock (DispatchTime / mach_absolute_time).
// Audio gets onto that clock through the `audio` lines (when each chunk of
// mic.wav arrived), and Soniox's own token times through the `stream_audio`
// lines (which mic.wav sample each stream's audio started at).
// assets/video/tools/manifest.py turns the folder into manifest.json.

import Foundation
import os

nonisolated final class SessionRecorder: @unchecked Sendable {
    static let enabledKey = "CatchlineRecordSession"
    static var isEnabled: Bool { UserDefaults.standard.bool(forKey: enabledKey) }

    static var recordingsDirectory: URL {
        URL.documentsDirectory.appending(path: "SessionRecordings", directoryHint: .isDirectory)
    }

    /// The session being recorded. Stays set after `stop()` so the tail of
    /// results (Soniox finalizing after the user taps stop) is still logged;
    /// replaced when the next recorded session starts.
    static var current: SessionRecorder? { currentLock.withLock { $0 } }
    private static let currentLock = OSAllocatedUnfairLock<SessionRecorder?>(initialState: nil)

    let folder: URL
    private let startNanos: UInt64
    private let queue = DispatchQueue(label: "catchline.session-recorder")
    private let lock = NSLock()

    // Guarded by `lock`.
    private var capturedSamples = 0
    private var stopped = false
    /// Captured chunks not yet matched to a send, to find which mic.wav
    /// sample each stream's audio came from. Pruned to ~30 s.
    private var unsent: [(sample: Int, data: Data)] = []
    private var nextStreamNumber = 1
    private var streamNumbers: [ObjectIdentifier: Int] = [:]
    private var streamBytesSent: [Int: Int] = [:]
    private var streamNextSample: [Int: Int] = [:]

    // Touched only on `queue`.
    private var log: FileHandle?
    private var wav: FileHandle?
    private var wavDataBytes: UInt32 = 0

    private static let bytesPerSample = 2
    private static let sampleRate = Int(StreamAudioFormat.sampleRate)
    private static let maxUnsentSamples = sampleRate * 30

    // MARK: - Lifecycle

    /// The audio source for a new captioning session: recorded when the switch
    /// is on. When it's off, the previous recording stops taking results too.
    static func wrap(_ source: AudioSource) -> AudioSource {
        if isEnabled { return RecordingAudioSource(wrapping: source) }
        let previous = currentLock.withLock { state -> SessionRecorder? in
            defer { state = nil }
            return state
        }
        previous?.close()
        return source
    }

    /// Starts recording a new session (call when the audio source starts).
    @discardableResult
    static func begin() -> SessionRecorder? {
        let recorder: SessionRecorder
        do { recorder = try SessionRecorder() } catch {
            print("[recorder] couldn't start:", error)
            return nil
        }
        let previous = currentLock.withLock { state -> SessionRecorder? in
            let old = state
            state = recorder
            return old
        }
        previous?.close()
        return recorder
    }

    private init() throws {
        startNanos = DispatchTime.now().uptimeNanoseconds
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyyMMdd-HHmmss"
        folder = Self.recordingsDirectory.appending(path: formatter.string(from: .now), directoryHint: .isDirectory)
        let fm = FileManager.default
        try fm.createDirectory(at: folder, withIntermediateDirectories: true)

        let info: [String: Any] = [
            "format": "catchline-session-recording",
            "version": 1,
            "started_at": ISO8601DateFormatter.string(from: .now, timeZone: .current, formatOptions: [.withInternetDateTime, .withFractionalSeconds]),
            "clock": "t_ms = milliseconds since session start, monotonic host clock (DispatchTime.uptimeNanoseconds)",
            "audio": ["file": "mic.wav", "sample_rate": Self.sampleRate, "channels": 1, "encoding": "pcm_s16le",
                      "note": "every chunk the app captured, in order, including silence it didn't stream"],
            "device_model": Self.deviceModel,
            "system": Self.systemVersion,
            "app_version": Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "",
            "app_build": Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "",
            "build_configuration": "Debug",
            "audio_file_input": AppConfig.audioFilePath as Any,
        ]
        try JSONSerialization.data(withJSONObject: info, options: [.prettyPrinted, .sortedKeys])
            .write(to: folder.appending(path: "info.json"))

        let logURL = folder.appending(path: "session.jsonl")
        let wavURL = folder.appending(path: "mic.wav")
        fm.createFile(atPath: logURL.path, contents: nil)
        fm.createFile(atPath: wavURL.path, contents: Self.wavHeader(dataBytes: 0))
        log = try FileHandle(forWritingTo: logURL)
        wav = try FileHandle(forWritingTo: wavURL)
        try wav?.seekToEnd()

        write(["type": "start", "t_ms": 0.0, "wall": info["started_at"] as Any])
    }

    /// The user stopped captioning (the audio source stopped).
    func stop() {
        let t = now()
        let already = lock.withLock { () -> Bool in
            defer { stopped = true }
            return stopped
        }
        guard !already else { return }
        write(["type": "stop", "t_ms": t])
    }

    /// Waits until everything logged so far is on disk (tests).
    func flush() {
        queue.sync {}
    }

    private func close() {
        queue.async { [self] in
            try? log?.close()
            try? wav?.close()
            log = nil
            wav = nil
        }
    }

    // MARK: - Events

    /// A chunk of 16 kHz Int16 audio from the source (any thread).
    func captured(_ data: Data) {
        let t = now()
        let (sample, first) = lock.withLock { () -> (Int, Bool) in
            let sample = capturedSamples
            capturedSamples += data.count / Self.bytesPerSample
            unsent.append((sample, data))
            while let head = unsent.first, capturedSamples - head.sample > Self.maxUnsentSamples {
                unsent.removeFirst()
            }
            return (sample, sample == 0)
        }
        if first { write(["type": "audio_first", "t_ms": t]) }
        // `t_ms` is when the chunk reached the app: its last sample was
        // captured just before (one hardware buffer of latency).
        write(["type": "audio", "t_ms": t, "sample": sample, "frames": data.count / Self.bytesPerSample])
        queue.async { [self] in
            guard let wav else { return }
            wav.write(data)
            wavDataBytes &+= UInt32(data.count)
            // Keep the header valid as we go, so a crash still leaves a playable file.
            try? wav.seek(toOffset: 4)
            wav.write(Self.le32(36 + wavDataBytes))
            try? wav.seek(toOffset: 40)
            wav.write(Self.le32(wavDataBytes))
            _ = try? wav.seekToEnd()
        }
    }

    /// A Soniox stream was opened with this config. The key travels in the
    /// connection's Authorization header and is never in the config; a stray
    /// `api_key` would still be dropped, so a recording can't leak one.
    func streamOpened(_ stream: AnyObject, config: Data) {
        let t = now()
        let number = lock.withLock { () -> Int in
            let number = nextStreamNumber
            nextStreamNumber += 1
            streamNumbers[ObjectIdentifier(stream)] = number
            return number
        }
        var object = (try? JSONSerialization.jsonObject(with: config)) as? [String: Any] ?? [:]
        object.removeValue(forKey: "api_key")
        write(["type": "stream_open", "t_ms": t, "stream": number, "config": object])
    }

    /// Audio is about to be sent on a stream. Logs a `stream_audio` line when
    /// the stream's audio starts or jumps (so stream time maps to mic.wav).
    func sent(_ data: Data, on stream: AnyObject) {
        let t = now()
        let line = lock.withLock { () -> [String: Any]? in
            guard let number = streamNumbers[ObjectIdentifier(stream)] else { return nil }
            let streamMs = Double(streamBytesSent[number, default: 0]) / Double(Self.bytesPerSample * Self.sampleRate) * 1000
            streamBytesSent[number, default: 0] += data.count
            guard let index = unsent.firstIndex(where: { $0.data == data }) else {
                streamNextSample[number] = nil
                return ["type": "stream_audio_unmatched", "t_ms": t, "stream": number, "stream_ms": streamMs,
                        "frames": data.count / Self.bytesPerSample]
            }
            let sample = unsent[index].sample
            unsent.removeFirst(index + 1)
            let contiguous = streamNextSample[number] == sample
            streamNextSample[number] = sample + data.count / Self.bytesPerSample
            return contiguous ? nil : ["type": "stream_audio", "t_ms": t, "stream": number, "stream_ms": streamMs, "sample": sample]
        }
        if let line { write(line) }
    }

    /// A control message (e.g. face-to-face `finalize`) sent on a stream.
    func sentControl(_ name: String, on stream: AnyObject) {
        let t = now()
        let number = lock.withLock { streamNumbers[ObjectIdentifier(stream)] }
        write(["type": "stream_control", "t_ms": t, "stream": number as Any, "control": name])
    }

    /// A raw message from Soniox, stamped the moment it arrived.
    func received(_ raw: Data, on stream: AnyObject, at t: Double) {
        let number = lock.withLock { streamNumbers[ObjectIdentifier(stream)] }
        let response = (try? JSONSerialization.jsonObject(with: raw)) ?? String(decoding: raw, as: UTF8.self)
        write(["type": "message", "t_ms": t, "stream": number as Any, "response": response])
    }

    /// Milliseconds since the session started, on the session clock.
    func now() -> Double {
        let nanos = DispatchTime.now().uptimeNanoseconds
        return (Double(nanos &- startNanos) / 1_000_000 * 10).rounded() / 10
    }

    // MARK: - Writing

    private func write(_ object: [String: Any]) {
        guard var data = try? JSONSerialization.data(withJSONObject: object, options: [.sortedKeys, .withoutEscapingSlashes]) else { return }
        data.append(0x0A)
        let line = data
        queue.async { [self] in log?.write(line) }
    }

    private static func wavHeader(dataBytes: UInt32) -> Data {
        var header = Data()
        let byteRate = UInt32(sampleRate * bytesPerSample)
        header.append(contentsOf: Array("RIFF".utf8)); header.append(le32(36 + dataBytes))
        header.append(contentsOf: Array("WAVE".utf8))
        header.append(contentsOf: Array("fmt ".utf8)); header.append(le32(16))
        header.append(le16(1)); header.append(le16(1)) // PCM, mono
        header.append(le32(UInt32(sampleRate))); header.append(le32(byteRate))
        header.append(le16(UInt16(bytesPerSample))); header.append(le16(16))
        header.append(contentsOf: Array("data".utf8)); header.append(le32(dataBytes))
        return header
    }

    private static func le32(_ value: UInt32) -> Data { withUnsafeBytes(of: value.littleEndian) { Data($0) } }
    private static func le16(_ value: UInt16) -> Data { withUnsafeBytes(of: value.littleEndian) { Data($0) } }

    private static var systemVersion: String {
        let v = ProcessInfo.processInfo.operatingSystemVersion
        return "iOS \(v.majorVersion).\(v.minorVersion).\(v.patchVersion)"
    }

    private static var deviceModel: String {
        if let simulated = ProcessInfo.processInfo.environment["SIMULATOR_MODEL_IDENTIFIER"] { return "Simulator \(simulated)" }
        var info = utsname()
        uname(&info)
        return withUnsafeBytes(of: &info.machine) { String(decoding: $0.prefix(while: { $0 != 0 }), as: UTF8.self) }
    }
}

/// Wraps the real audio source so every captured chunk also goes to mic.wav.
nonisolated final class RecordingAudioSource: AudioSource, @unchecked Sendable {
    private let inner: AudioSource
    private var recorder: SessionRecorder?

    init(wrapping inner: AudioSource) { self.inner = inner }

    func start(onEvent: @escaping @Sendable (AudioCaptureEvent) -> Void) throws {
        let recorder = SessionRecorder.begin()
        self.recorder = recorder
        try inner.start { event in
            if case let .chunk(data) = event { recorder?.captured(data) }
            onEvent(event)
        }
    }

    func stop() {
        inner.stop()
        recorder?.stop()
    }
}

/// Zips a recording folder for the share sheet (AirDrop, Save to Files).
nonisolated enum SessionRecordingArchive {
    static func zip(_ folder: URL) throws -> URL {
        var result: Result<URL, Error> = .failure(CocoaError(.fileReadUnknown))
        var coordinationError: NSError?
        NSFileCoordinator().coordinate(readingItemAt: folder, options: .forUploading, error: &coordinationError) { zipped in
            // The coordinator deletes `zipped` when this block returns: copy it out.
            let out = FileManager.default.temporaryDirectory.appending(path: folder.lastPathComponent + ".zip")
            result = Result {
                try? FileManager.default.removeItem(at: out)
                try FileManager.default.copyItem(at: zipped, to: out)
                return out
            }
        }
        if let coordinationError { throw coordinationError }
        return try result.get()
    }
}
#endif
