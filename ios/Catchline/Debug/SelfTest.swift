#if DEBUG
// Debug builds only: none of this file is compiled into Release (App Store) builds.
//
// The automated self-test (tools/selftest, docs/selftest/README.md):
//
// - `SelfTest.mark(_:_:)` — the metrics probe. The app calls it at key
//   moments (touch down on the talk bar, stream open, first caption, first
//   sound…); each call is one JSON line in `<dir>/<label>.jsonl`:
//       {"t": 123456.789, "e": "bar.down", ...fields}
//   `t` is milliseconds on the host's monotonic clock (mach uptime, the same
//   clock in every simulator process), so the UI test can line its own
//   actions up with the app's events.
// - A main-thread hang watchdog: stalls over 250 ms are logged as `hang`.
// - `ScenarioFeed` + `ScenarioAudioSource` — scripted audio instead of the
//   microphone: silence by default, speech clips triggered by events (talk
//   bar pressed → my clip; speech ended → their reply; listening started →
//   a lecture). Each clip's speech onset and end are logged with the exact
//   feed time, so latency is measured from when the speech really happened.
//
// Launch arguments (all optional; nothing happens without them):
//   -CatchlineSelfTestLabel <name>   turns the probe on; the log file's name
//   -CatchlineSelfTestDir <path>     where logs go (default Documents/SelfTest;
//                                    a host path works in the simulator)
//   -CatchlineScenario <path.json>   scripted audio (see ScenarioFeed)
//   -CatchlineResetState YES         wipe this app's settings first (true first launch)
//   -CatchlineSeed <path.json>       then write these settings ({"key": value})
//   -CatchlineMockURL <url>          mock API base (default http://localhost:5173)
//   -CatchlineSeedJSON <base64>      the seed inline (a real iPhone can't read a Mac path)
//   -CatchlineSlowConnect <seconds>  opening a stream takes this much longer, and can't be
//                                    hurried by cancelling (a slow network)
//
// A relative -CatchlineSelfTestDir is under Documents (a real iPhone). The
// real-device mode (-CatchlineSelfTestHub …) is in SelfTestDevice.swift.

import Foundation
import AVFoundation
import os

nonisolated enum SelfTest {
    /// Milliseconds on the host's monotonic clock.
    static func nowMs() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1_000_000 }

    static let label: String? = UserDefaults.standard.string(forKey: "CatchlineSelfTestLabel")
    static var isEnabled: Bool { label != nil }

    private static let queue = DispatchQueue(label: "catchline.selftest.log")
    /// `<dir>/<label>.jsonl`; a relative dir is under Documents (a real iPhone).
    static let logURL: URL? = {
        guard let label else { return nil }
        let dir = UserDefaults.standard.string(forKey: "CatchlineSelfTestDir").map { path in
            path.hasPrefix("/") ? URL(fileURLWithPath: path) : URL.documentsDirectory.appending(path: path, directoryHint: .isDirectory)
        } ?? URL.documentsDirectory.appending(path: "SelfTest", directoryHint: .isDirectory)
        return dir.appending(path: "\(label).jsonl")
    }()
    private static let handle: FileHandle? = {
        guard let url = logURL else { return nil }
        try? FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        if !FileManager.default.fileExists(atPath: url.path) { FileManager.default.createFile(atPath: url.path, contents: nil) }
        let handle = try? FileHandle(forWritingTo: url)
        _ = try? handle?.seekToEnd()
        return handle
    }()

    /// Once per process, first thing in `CatchlineApp.init`.
    @MainActor
    static func bootstrap() {
        let defaults = UserDefaults.standard
        if defaults.bool(forKey: "CatchlineResetState"), let bundle = Bundle.main.bundleIdentifier {
            // Launch arguments live in their own domain and survive this.
            defaults.removePersistentDomain(forName: bundle)
        }
        if let path = defaults.string(forKey: "CatchlineSeed"),
           let data = FileManager.default.contents(atPath: path),
           let seed = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
            for (key, value) in seed { defaults.set(value, forKey: key) }
        }
        if let seed = DeviceSelfTest.json(forKey: "CatchlineSeedJSON") as? [String: Any] {
            for (key, value) in seed { defaults.set(value, forKey: key) }
        }
        guard isEnabled else { return }
        mark("app.launch", ["process_start": processStartMs() as Any, "build": Bundle.main.infoDictionary?["CFBundleVersion"] as Any,
                            "device": DeviceSelfTest.isEnabled])
        HangWatchdog.start()
        _ = ScenarioFeed.shared
        DeviceSelfTest.start()
    }

    static func slowConnect() async {
        let seconds = UserDefaults.standard.double(forKey: "CatchlineSlowConnect")
        guard isEnabled, seconds > 0 else { return }
        await withCheckedContinuation { c in DispatchQueue.global().asyncAfter(deadline: .now() + seconds) { c.resume() } }
    }

    /// One probe event. Cheap no-op unless the self-test is on.
    static func mark(_ event: String, _ fields: [String: Any] = [:], at time: Double? = nil) {
        guard isEnabled else { return }
        let t = time ?? nowMs()
        var line = fields
        line["t"] = t
        line["e"] = event
        queue.async {
            guard let data = try? JSONSerialization.data(withJSONObject: line, options: [.sortedKeys]) else { return }
            handle?.write(data + Data("\n".utf8))
            HubLink.shared?.send(data)
        }
        ScenarioFeed.shared?.notify(event)
        RemoteCues.shared?.notify(event, at: t)
        if DeviceSelfTest.isEnabled { OwnVoice.notify(event, at: t) }
    }

    /// When this process started, on the `nowMs()` clock.
    static func processStartMs() -> Double? {
        var info = kinfo_proc()
        var size = MemoryLayout<kinfo_proc>.stride
        var mib: [Int32] = [CTL_KERN, KERN_PROC, KERN_PROC_PID, getpid()]
        guard sysctl(&mib, 4, &info, &size, nil, 0) == 0 else { return nil }
        let start = info.kp_proc.p_un.__p_starttime
        let startWall = Double(start.tv_sec) * 1000 + Double(start.tv_usec) / 1000
        let nowWall = Date.now.timeIntervalSince1970 * 1000
        return nowMs() - (nowWall - startWall)
    }
}

/// Main-thread stalls over 250 ms, logged when they end (`hang`, `ms`).
/// On a real iPhone (device mode) stalls of 100–250 ms are logged too (`stall`).
nonisolated enum HangWatchdog {
    private static let lastSeen = OSAllocatedUnfairLock(initialState: SelfTest.nowMs())
    static let thresholdMs = 250.0
    static let stallMs = 100.0

    static func start() {
        let watchFrom = DeviceSelfTest.isEnabled ? stallMs : thresholdMs
        let thread = Thread {
            var worst = 0.0
            var started: Double?
            while true {
                DispatchQueue.main.async { lastSeen.withLock { $0 = SelfTest.nowMs() } }
                Thread.sleep(forTimeInterval: 0.05)
                let now = SelfTest.nowMs()
                let gap = now - lastSeen.withLock { $0 }
                if gap > watchFrom {
                    if started == nil { started = now - gap }
                    worst = max(worst, gap)
                } else if let begin = started {
                    SelfTest.mark(worst > thresholdMs ? "hang" : "stall", ["ms": (worst).rounded()], at: begin)
                    started = nil
                    worst = 0
                }
            }
        }
        thread.name = "catchline.selftest.hangs"
        thread.qualityOfService = .userInteractive
        thread.start()
    }
}

/// Scripted audio for a scenario (`-CatchlineScenario path.json`):
///
///     {"cues": [
///       {"on": "bar.down", "n": 1, "delay": 0.4, "clip": "/path/me_zh_station.wav",
///        "onset_ms": 0, "end_ms": 2500, "name": "me_zh_station"},
///       {"on": "speech.end", "n": 1, "delay": 1.0, "clip": "/path/es_reply.wav", ...},
///       {"on": "audio.start", "delay": 1.5, "clip": "/path/es_talk.wav", ...}
///     ]}
///
/// `on` is any probe event; `n` the occurrence (1 = first, default 1; 0 =
/// every time). The clip plays `delay` seconds later on the feed's timeline,
/// whether or not the "microphone" is running then: speech that starts
/// before capture does is lost, as it would be in the room.
///
/// While the "microphone" runs, a clip's start is rounded up to its 100 ms
/// chunk grid, so the audio Soniox gets is the same from run to run: its
/// reading of a sentence's first word changes with where that word falls
/// (measured 2026-12-08: the same clip 0 % or 57 % CER on a few ms' shift),
/// which made the recognition-accuracy check flaky.
nonisolated final class ScenarioFeed: @unchecked Sendable {
    struct Cue {
        var on: String
        var n: Int
        var delay: Double
        var name: String
        var file: String
        var onsetMs: Double
        var endMs: Double
    }

    private struct Playing {
        var name: String
        var samples: [Int16]
        var startMs: Double
        var onsetMs: Double
        var endMs: Double
        var onsetLogged = false
        var endLogged = false
        var durationMs: Double { Double(samples.count) / 16 }
    }

    static let shared: ScenarioFeed? = {
        guard let path = UserDefaults.standard.string(forKey: "CatchlineScenario"),
              let data = FileManager.default.contents(atPath: path),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let cues = json["cues"] as? [[String: Any]] else { return nil }
        return ScenarioFeed(cues: cues.compactMap { c in
            guard let on = c["on"] as? String, let file = c["clip"] as? String else { return nil }
            return Cue(on: on, n: c["n"] as? Int ?? 1, delay: c["delay"] as? Double ?? 0,
                       name: c["name"] as? String ?? URL(fileURLWithPath: file).deletingPathExtension().lastPathComponent,
                       file: file, onsetMs: c["onset_ms"] as? Double ?? 0, endMs: c["end_ms"] as? Double ?? 0)
        })
    }()

    private let lock = NSLock()
    private let cues: [Cue]
    private var counts: [String: Int] = [:]
    private var playing: [Playing] = []
    private var cache: [String: [Int16]] = [:]
    /// When the running "microphone" started (its chunk grid), nil when off.
    private var grid: Double?

    private init(cues: [Cue]) {
        self.cues = cues
        // Decode every clip up front: a trigger must not wait on the disk.
        for cue in cues where cache[cue.file] == nil { cache[cue.file] = Self.load(cue.file) }
    }

    /// A probe event happened: start the clips waiting for it.
    func notify(_ event: String) {
        let now = SelfTest.nowMs()
        let due: [Cue] = lock.withLock {
            guard cues.contains(where: { $0.on == event }) else { return [] }
            counts[event, default: 0] += 1
            let count = counts[event]!
            return cues.filter { $0.on == event && ($0.n == 0 || $0.n == count) }
        }
        for cue in due {
            guard let samples = lock.withLock({ cache[cue.file] }) ?? nil else {
                SelfTest.mark("clip.error", ["clip": cue.name])
                continue
            }
            var start = now + cue.delay * 1000
            if let grid = lock.withLock({ grid }), start > grid {
                start = grid + ((start - grid) / 100).rounded(.up) * 100
            }
            SelfTest.mark("clip.scheduled", ["clip": cue.name, "start": start, "trigger": event])
            lock.withLock {
                playing.append(Playing(name: cue.name, samples: samples, startMs: start, onsetMs: cue.onsetMs, endMs: cue.endMs))
            }
        }
    }

    /// The audio heard in [from, from + count samples), mixed; logs speech
    /// onsets and ends that fall in it. `captured`: the app is listening.
    func render(from: Double, count: Int) -> [Int16] {
        // A quiet room, not digital zero: real microphones always hiss a
        // little (~-66 dBFS here, far below the app's -44 dBFS "sound" level).
        var out = (0..<count).map { _ in Int16.random(in: -16...16) }
        let to = from + Double(count) / 16
        var events: [(String, [String: Any], Double)] = []
        lock.withLock {
            for i in playing.indices {
                var p = playing[i]
                let offset = Int(((from - p.startMs) * 16).rounded())
                for j in 0..<count {
                    let k = offset + j
                    if k >= 0, k < p.samples.count {
                        out[j] = Int16(clamping: Int(out[j]) + Int(p.samples[k]))
                    }
                }
                let onsetAt = p.startMs + p.onsetMs
                let endAt = p.startMs + p.endMs
                if !p.onsetLogged, to >= onsetAt {
                    p.onsetLogged = true
                    events.append(("clip.onset", ["clip": p.name, "lost_ms": max(0, from - onsetAt).rounded()], onsetAt))
                }
                if !p.endLogged, to >= endAt {
                    p.endLogged = true
                    events.append(("clip.end", ["clip": p.name], endAt))
                }
                playing[i] = p
            }
            playing.removeAll { from > $0.startMs + $0.durationMs }
        }
        for (event, fields, time) in events { SelfTest.mark(event, fields, at: time) }
        return out
    }

    /// The "microphone" started at `start` (nil: stopped).
    func setGrid(_ start: Double?) {
        lock.withLock { grid = start }
    }

    /// Nothing is listening: clips that ended meanwhile were never heard.
    func idle(until now: Double) {
        let missed: [String] = lock.withLock {
            let gone = playing.filter { now > $0.startMs + $0.durationMs && !$0.onsetLogged }.map(\.name)
            playing.removeAll { now > $0.startMs + $0.durationMs }
            return gone
        }
        for name in missed { SelfTest.mark("clip.missed", ["clip": name]) }
    }

    private static func load(_ path: String) -> [Int16]? {
        guard let file = try? AVAudioFile(forReading: URL(fileURLWithPath: path)),
              let source = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length)),
              (try? file.read(into: source)) != nil,
              let converter = AVAudioConverter(from: file.processingFormat, to: StreamAudioFormat.pcm) else { return nil }
        let capacity = AVAudioFrameCount(Double(source.frameLength) * StreamAudioFormat.sampleRate / source.format.sampleRate) + 64
        guard let pcm = AVAudioPCMBuffer(pcmFormat: StreamAudioFormat.pcm, frameCapacity: capacity) else { return nil }
        var fed = false
        converter.convert(to: pcm, error: nil) { _, status in
            if fed { status.pointee = .endOfStream; return nil }
            fed = true
            status.pointee = .haveData
            return source
        }
        return Array(UnsafeBufferPointer(start: pcm.int16ChannelData![0], count: Int(pcm.frameLength)))
    }
}

/// The scripted "microphone": 100 ms chunks of the feed, delivered at the
/// end of each 100 ms like a real input tap, on a drift-free schedule.
nonisolated final class ScenarioAudioSource: AudioSource, @unchecked Sendable {
    private let feed: ScenarioFeed
    private let loudspeaker: Bool
    private let lock = NSLock()
    private var running = false
    private let queue = DispatchQueue(label: "catchline.selftest.feed", qos: .userInitiated)

    init(feed: ScenarioFeed, loudspeaker: Bool) {
        self.feed = feed
        self.loudspeaker = loudspeaker
    }

    func start(onEvent: @escaping @Sendable (AudioCaptureEvent) -> Void) throws {
        // Face to face in the simulator: playback needs an active session.
        if loudspeaker { try SharedAudio.shared.microphoneWillStart(loudspeaker: true) }
        lock.withLock { running = true }
        let chunkMs = 100.0
        let start = SelfTest.nowMs()
        feed.idle(until: start)
        feed.setGrid(start)
        SelfTest.mark("audio.start", [:], at: start)
        var from = start
        func tick() {
            guard lock.withLock({ running }) else { return }
            let samples = feed.render(from: from, count: Int(chunkMs * 16))
            from += chunkMs
            let data = samples.withUnsafeBufferPointer { Data(buffer: $0) }
            onEvent(.chunk(data))
            let next = DispatchTime(uptimeNanoseconds: UInt64((from + chunkMs) * 1_000_000))
            queue.asyncAfter(deadline: next, execute: tick)
        }
        queue.asyncAfter(deadline: DispatchTime(uptimeNanoseconds: UInt64((start + chunkMs) * 1_000_000)), execute: tick)
    }

    func stop() {
        lock.withLock { running = false }
        feed.setGrid(nil)
        if loudspeaker {
            SharedAudio.shared.microphoneWillStop()
            SharedAudio.shared.microphoneDidStop()
        }
        SelfTest.mark("audio.stop")
    }
}
#endif
