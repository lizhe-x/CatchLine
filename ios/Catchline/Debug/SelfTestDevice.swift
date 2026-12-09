#if DEBUG
// Debug builds only: none of this file is compiled into Release (App Store) builds.
//
// Phase 2 of the self-test (docs/selftest/README.md, “第二阶段：真机”): the
// app on a real iPhone with its real microphone, and the Mac next to it
// playing the scenario's speech out of its speaker. tools/selftest/device_hub.py
// runs on the Mac (local network only, for the length of one run).
//
// Launch arguments (on top of SelfTest.swift's):
//   -CatchlineSelfTestHub <base64url>  the hub, http://<address>:<port>[,<address>:<port>…]/<run token>
//                                      (the Mac's Wi-Fi address, then its USB one: an app's
//                                      Wi-Fi can be switched off per app, see HubLink);
//                                      turns all of this on, and is the mock API too
//   -CatchlineRemoteCues <base64url>   {"cues": [...]}, the same cues as
//                                      -CatchlineScenario, but the clips play on the Mac
//   -CatchlineSelfTestReaderPort <n>   loopback port for the UI test runner (default 5199)
//   -CatchlineRoomCheck <seconds>      only measure how loud the room is (see RoomCheck)
//   -CatchlineWatchOtherAudio YES      log whether another app's audio plays (see OtherAudio)
//
// URLs and JSON go in base64url: launched on a real iPhone, an argument's
// "//" arrives as "/" (http://… became http:/…).
//
// With the hub set:
// - HubLink: every probe line also goes to the hub (a live copy on the Mac),
//   and the offset between this phone's clock and the Mac's is kept from the
//   fastest of a few round trips, every 10 s. Every timestamp the tests and
//   the report use stays on this phone's clock.
// - RemoteCues: when a cue's event happens, the hub is asked to play the clip
//   so that it is heard `delay` s after the event. `clip.onset` / `clip.end`
//   are logged at the times the Mac scheduled (converted to this clock), and
//   `lost_ms` from when the microphone really started delivering audio.
//   `clip.heard` checks the schedule against the sound the microphone picked up.
// - MicProbe wraps the real microphone: how long starting it blocked the
//   caller (`mic.started`, on the main thread), when the first audio arrived
//   (`mic.first_chunk`, and `audio.start` like the simulator's feed), and sound
//   onsets above the room's noise floor (`mic.sound_on` / `mic.sound_off`): the
//   Mac's speech arriving, and the phone's own voice.
// - EventReader: the UI test runner is another app on the phone and can't read
//   our files, so it asks over loopback (127.0.0.1 only).

import AVFoundation
import Foundation
import Network
import os

nonisolated enum DeviceSelfTest {
    /// The hub's addresses, in the order to try ("http://a:p,b:p/<token>" → one URL each).
    static let hubs: [URL] = {
        guard let raw = UserDefaults.standard.string(forKey: "CatchlineSelfTestHub") else { return [] }
        let text = decode(raw).flatMap { String(data: $0, encoding: .utf8) } ?? raw
        guard let schemeEnd = text.range(of: "://") else { return [] }
        let rest = text[schemeEnd.upperBound...]
        guard let slash = rest.firstIndex(of: "/") else { return [] }
        return rest[..<slash].split(separator: ",").compactMap {
            URL(string: "\(text[..<schemeEnd.lowerBound])://\($0)\(rest[slash...])")
        }
    }()
    static var hub: URL? { hubs.first }
    static var isEnabled: Bool { hub != nil && SelfTest.isEnabled }
    static let readerPort: UInt16 = {
        let port = UserDefaults.standard.integer(forKey: "CatchlineSelfTestReaderPort")
        return port > 0 && port < 65536 ? UInt16(port) : 5199
    }()

    /// Base64url launch arguments: a JSON value passed as plain `-Key {...}`
    /// could be read as an old-style property list by the argument domain,
    /// and a real iPhone's launch turns "//" into "/".
    static func json(forKey key: String) -> Any? {
        guard let text = UserDefaults.standard.string(forKey: key) else { return nil }
        return try? JSONSerialization.jsonObject(with: decode(text) ?? Data(text.utf8))
    }

    static func decode(_ text: String) -> Data? {
        var b64 = text.replacingOccurrences(of: "-", with: "+").replacingOccurrences(of: "_", with: "/")
        b64 += String(repeating: "=", count: (4 - b64.count % 4) % 4)
        return Data(base64Encoded: b64)
    }

    /// Once per process, from SelfTest.bootstrap.
    static func start() {
        guard isEnabled, let hub else { return }
        // The hub is the mock API too (AppConfig reads this when -CatchlineLocalMock is on);
        // HubLink switches it to whichever address answers.
        UserDefaults.standard.set(hub.absoluteString, forKey: "CatchlineMockURL")
        NetworkPath.start()
        HubLink.shared?.start()
        _ = RemoteCues.shared
        EventReader.shared.start(port: readerPort)
        RoomCheck.startIfAsked()
        OtherAudio.startIfAsked()
    }
}

/// `-CatchlineWatchOtherAudio YES`: whether another app's audio plays, from the
/// first moment on (`other.audio`, when it changes). Opening CatchLine must not
/// stop somebody's music: up to 2.0.1 it did.
nonisolated enum OtherAudio {
    static func startIfAsked() {
        guard UserDefaults.standard.bool(forKey: "CatchlineWatchOtherAudio") else { return }
        let thread = Thread {
            var last: Bool?
            while true {
                let playing = AVAudioSession.sharedInstance().isOtherAudioPlaying
                if playing != last { SelfTest.mark("other.audio", ["playing": playing]) }
                last = playing
                Thread.sleep(forTimeInterval: 0.1)
            }
        }
        thread.name = "catchline.selftest.otheraudio"
        thread.start()
    }
}

/// Is anyone talking in the room? Asked before a run plays anything
/// (`-CatchlineRoomCheck <seconds>`, DeviceTests.testRoomIsQuiet). Only the
/// loudness at the phone's microphone is measured: nothing is recorded, and
/// nothing goes to the recognizer. Answers with one `room.check` event.
nonisolated enum RoomCheck {
    static func startIfAsked() {
        let seconds = UserDefaults.standard.double(forKey: "CatchlineRoomCheck")
        guard seconds > 0 else { return }
        guard AVAudioApplication.shared.recordPermission == .granted else {
            return SelfTest.mark("room.check", ["permission": false])
        }
        let audio = SharedAudio.shared
        let microphone = MicProbe.wrap(MicrophoneSource())
        let from = SelfTest.nowMs() + 1000 // not the microphone's own start-up noise
        audio.enqueue {
            do { try microphone.start { _ in } } catch { SelfTest.mark("room.check", ["permission": true, "error": "\(error)"]) }
        }
        DispatchQueue.global().asyncAfter(deadline: .now() + seconds) {
            audio.enqueue {
                microphone.stop()
                let levels = MicProbe.levels(from: from, to: SelfTest.nowMs()).map(\.db).sorted()
                guard !levels.isEmpty else { return }
                let floor = levels[levels.count / 10]
                let loud = levels.filter { $0 > max(floor + 12, -55) }.count
                SelfTest.mark("room.check", ["permission": true, "loud_ms": loud * 20, "measured_ms": levels.count * 20,
                                             "floor_db": floor.rounded(), "peak_db": (levels.last ?? 0).rounded()])
            }
        }
    }
}

// MARK: - Hub: events out, clock offset, clip playback

/// The phone may reach the Mac over Wi-Fi or over USB (the Mac's Internet
/// Sharing gives the phone a wired interface): on China-region iPhones an app's
/// Wi-Fi can be off ("无线数据", per app), and then only the wired path works.
/// Each address is tried until one answers; that one is used (and is the mock API).
nonisolated final class HubLink: @unchecked Sendable {
    static let shared: HubLink? = DeviceSelfTest.isEnabled && !DeviceSelfTest.hubs.isEmpty ? HubLink(bases: DeviceSelfTest.hubs) : nil

    private let bases: [URL]
    private var current = 0 // under `lock`
    private var base: URL { lock.withLock { bases[current] } }
    private let session: URLSession
    private let queue = DispatchQueue(label: "catchline.selftest.hub")
    private let playQueue = DispatchQueue(label: "catchline.selftest.play", qos: .userInitiated)
    private var outbox: [Data] = []
    private var flushing = false
    private let lock = NSLock()
    /// Best (fastest) clock samples, newest last: (taken at, offset, round trip).
    private var samples: [(at: Double, offset: Double, rtt: Double)] = []
    /// Why the hub didn't answer last time (for the test's failure message).
    private var lastError: String?

    private init(bases: [URL]) {
        self.bases = bases
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 5
        config.waitsForConnectivity = false
        config.httpMaximumConnectionsPerHost = 4
        session = URLSession(configuration: config)
    }

    func start() {
        let thread = Thread { [self] in clockLoop() }
        thread.name = "catchline.selftest.clock"
        thread.qualityOfService = .userInitiated
        thread.start()
    }

    /// The hub answered and the clock is known.
    var isReady: Bool { offset != nil }

    /// Mac clock − phone clock (ms), from the fastest round trip of the last minute.
    var offset: Double? {
        lock.withLock {
            let now = SelfTest.nowMs()
            let recent = samples.filter { now - $0.at < 60_000 }
            return (recent.isEmpty ? samples.suffix(1) : recent).min { $0.rtt < $1.rtt }?.offset
        }
    }

    var bestRoundTrip: Double? { lock.withLock { samples.map(\.rtt).min() } }
    var problem: String? { lock.withLock { lastError } }

    // MARK: events (a live copy on the Mac; the phone's own file is the record)

    func send(_ line: Data) {
        queue.async { [self] in
            outbox.append(line)
            if !flushing {
                flushing = true
                queue.asyncAfter(deadline: .now() + 0.25) { self.flush() }
            }
        }
    }

    private func flush() {
        let lines = outbox
        outbox = []
        guard !lines.isEmpty else {
            flushing = false
            return
        }
        var body = Data(#"{"label":"#.utf8)
        body += (try? JSONSerialization.data(withJSONObject: SelfTest.label ?? "", options: .fragmentsAllowed)) ?? Data("\"\"".utf8)
        body += Data(#","lines":["#.utf8)
        for (i, line) in lines.enumerated() {
            if i > 0 { body += Data(",".utf8) }
            body += line
        }
        body += Data("]}".utf8)
        var request = URLRequest(url: base.appending(path: "events"))
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = body
        session.dataTask(with: request) { [self] _, response, error in
            let ok = error == nil && (response as? HTTPURLResponse)?.statusCode == 200
            queue.async {
                if !ok { self.outbox = Array((lines + self.outbox).suffix(20_000)) }
                if self.outbox.isEmpty {
                    self.flushing = false
                } else {
                    self.queue.asyncAfter(deadline: .now() + (ok ? 0.25 : 1)) { self.flush() }
                }
            }
        }.resume()
    }

    // MARK: clock

    private func clockLoop() {
        var failures = 0
        while true {
            let synced = syncRound(count: isReady ? 6 : 12)
            if synced {
                failures = 0
                Thread.sleep(forTimeInterval: 10)
            } else {
                failures += 1
                // Not reachable yet (the local-network prompt, Wi-Fi): keep trying.
                if failures == 1 || failures % 20 == 0 {
                    SelfTest.mark("hub.unreachable", ["tries": failures, "error": problem ?? "?", "path": NetworkPath.summary,
                                                      "routes": bases.map { "\($0.host() ?? "?"): \(NetworkPath.probe($0))" },
                                                      "addresses": NetworkPath.addresses()])
                }
                // Next address.
                lock.withLock { current = (current + 1) % bases.count }
                Thread.sleep(forTimeInterval: 0.5)
            }
        }
    }

    private func syncRound(count: Int) -> Bool {
        var best: (offset: Double, rtt: Double)?
        for _ in 0..<count {
            let t1 = SelfTest.nowMs()
            guard let reply = request("GET", "clock", body: nil, timeout: 2), let mac = reply["mac"] as? Double else {
                if best == nil { return false }
                continue
            }
            let t4 = SelfTest.nowMs()
            let rtt = t4 - t1
            let offset = mac - (t1 + t4) / 2
            if best == nil || rtt < best!.rtt { best = (offset, rtt) }
        }
        guard let best else { return false }
        let (first, url) = lock.withLock {
            samples.append((SelfTest.nowMs(), best.offset, best.rtt))
            if samples.count > 30 { samples.removeFirst() }
            return (samples.count == 1, bases[current])
        }
        if first {
            UserDefaults.standard.set(url.absoluteString, forKey: "CatchlineMockURL")
            SelfTest.mark("hub.route", ["host": url.host() ?? "?", "path": NetworkPath.summary])
        }
        SelfTest.mark("clock.sync", ["offset_ms": best.offset, "rtt_ms": (best.rtt * 10).rounded() / 10, "n": count, "first": first])
        return true
    }

    /// A blocking JSON request to the hub (background threads only).
    private func request(_ method: String, _ path: String, body: [String: Any]?, timeout: Double) -> [String: Any]? {
        var request = URLRequest(url: base.appending(path: path))
        request.httpMethod = method
        request.timeoutInterval = timeout
        if let body {
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        }
        let done = DispatchSemaphore(value: 0)
        let result = OSAllocatedUnfairLock<[String: Any]?>(uncheckedState: nil)
        session.dataTask(with: request) { [self] data, response, error in
            let status = (response as? HTTPURLResponse)?.statusCode
            if status == 200, let data, let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
                result.withLockUnchecked { $0 = json }
            } else {
                let why = error.map { e in
                    let ns = e as NSError
                    let path = ns.userInfo["_NSURLErrorNWPathKey"].map { " path: \($0)" } ?? ""
                    return "\(ns.domain) \(ns.code): \(e.localizedDescription)\(path)"
                } ?? "HTTP \(status ?? 0)"
                lock.withLock { lastError = why }
            }
            done.signal()
        }.resume()
        _ = done.wait(timeout: .now() + timeout + 0.5)
        return result.withLockUnchecked { $0 }
    }

    // MARK: clips

    /// Plays `cue`'s clip on the Mac so that its first sample is heard
    /// `delay` s after `eventTime` (phone clock); logs where it really landed.
    func play(_ cue: RemoteCues.Cue, trigger: String, eventTime: Double) {
        playQueue.async { [self] in
            let target = eventTime + cue.delay * 1000
            guard let offset else {
                SelfTest.mark("clip.error", ["clip": cue.name, "why": "no clock (hub unreachable)"])
                return
            }
            let reply = request("POST", "play", body: ["clip": cue.name, "file": cue.file, "at": target + offset,
                                                        "label": SelfTest.label ?? ""], timeout: 3)
            guard let reply, let macStart = reply["start"] as? Double else {
                SelfTest.mark("clip.error", ["clip": cue.name, "why": "hub didn't schedule it"])
                return
            }
            let start = macStart - offset
            SelfTest.mark("clip.scheduled", ["clip": cue.name, "start": start, "trigger": trigger,
                                             "late_ms": (start - target).rounded(), "mac_latency_ms": reply["latency"] ?? 0])
            ClipTimeline.follow(cue, start: start)
        }
    }
}

/// What the phone's network looks like (Wi-Fi up? local network allowed?),
/// for the "can't reach the hub" message.
nonisolated enum NetworkPath {
    private static let monitor = NWPathMonitor()
    private static let latest = OSAllocatedUnfairLock<String>(initialState: "unknown")

    static func start() {
        monitor.pathUpdateHandler = { path in
            var parts = ["\(path.status)"]
            if path.status != .satisfied { parts.append("reason \(path.unsatisfiedReason)") }
            parts.append("interfaces " + path.availableInterfaces.map { "\($0.name)(\($0.type))" }.joined(separator: ","))
            if path.usesInterfaceType(.wifi) { parts.append("on Wi-Fi") }
            if path.usesInterfaceType(.cellular) { parts.append("on cellular") }
            let text = parts.joined(separator: "; ")
            latest.withLock { $0 = text }
            SelfTest.mark("net.path", ["path": text])
        }
        monitor.start(queue: DispatchQueue(label: "catchline.selftest.path"))
    }

    static var summary: String { latest.withLock { $0 } }

    /// What a direct connection to the hub runs into (e.g. "Local network prohibited").
    static func probe(_ url: URL) -> String {
        guard let host = url.host(), let port = url.port.flatMap({ NWEndpoint.Port(rawValue: UInt16($0)) }) else {
            return "bad url (\(url.absoluteString.count) chars, starts \(url.absoluteString.prefix(12)))"
        }
        let connection = NWConnection(host: NWEndpoint.Host(host), port: port, using: .tcp)
        let result = OSAllocatedUnfairLock<String>(initialState: "no state after 3 s")
        let done = DispatchSemaphore(value: 0)
        connection.stateUpdateHandler = { state in
            let path = connection.currentPath
            let detail = path.map { p in
                "\(p.status), reason \(p.unsatisfiedReason), via " + p.availableInterfaces.map(\.name).joined(separator: ",")
                    + ", local \(p.localEndpoint.map { "\($0)" } ?? "-")"
            } ?? "no path"
            switch state {
            case .ready:
                result.withLock { $0 = "connects (\(detail))" }
                done.signal()
            case let .waiting(error), let .failed(error):
                result.withLock { $0 = "\(error) (\(detail))" }
                done.signal()
            default:
                break
            }
        }
        connection.start(queue: DispatchQueue(label: "catchline.selftest.probe"))
        _ = done.wait(timeout: .now() + 3)
        connection.cancel()
        return result.withLock { $0 }
    }

    /// This phone's IPv4 addresses by interface.
    static func addresses() -> String {
        var list: UnsafeMutablePointer<ifaddrs>?
        guard getifaddrs(&list) == 0, let first = list else { return "?" }
        defer { freeifaddrs(list) }
        var out: [String] = []
        for p in sequence(first: first, next: { $0.pointee.ifa_next }) {
            guard let addr = p.pointee.ifa_addr, addr.pointee.sa_family == UInt8(AF_INET) else { continue }
            var host = [CChar](repeating: 0, count: Int(NI_MAXHOST))
            getnameinfo(addr, socklen_t(addr.pointee.sa_len), &host, socklen_t(host.count), nil, 0, NI_NUMERICHOST)
            out.append("\(String(cString: p.pointee.ifa_name))=\(String(cString: host))")
        }
        return out.joined(separator: " ")
    }
}

// MARK: - Cues (same rules as ScenarioFeed: `on` event, `n`th time, `delay` s)

nonisolated final class RemoteCues: @unchecked Sendable {
    struct Cue {
        var on: String
        var n: Int
        var delay: Double
        var name: String
        var file: String
        var onsetMs: Double
        var endMs: Double
        var durationMs: Double
    }

    static let shared: RemoteCues? = {
        guard DeviceSelfTest.isEnabled,
              let json = DeviceSelfTest.json(forKey: "CatchlineRemoteCues") as? [String: Any],
              let cues = json["cues"] as? [[String: Any]] else { return nil }
        return RemoteCues(cues: cues.compactMap { c in
            guard let on = c["on"] as? String, let file = c["clip"] as? String else { return nil }
            let end = c["end_ms"] as? Double ?? 0
            return Cue(on: on, n: c["n"] as? Int ?? 1, delay: c["delay"] as? Double ?? 0,
                       name: c["name"] as? String ?? URL(fileURLWithPath: file).deletingPathExtension().lastPathComponent,
                       file: file, onsetMs: c["onset_ms"] as? Double ?? 0, endMs: end,
                       durationMs: c["duration_ms"] as? Double ?? end)
        })
    }()

    private let cues: [Cue]
    private let lock = NSLock()
    private var counts: [String: Int] = [:]

    private init(cues: [Cue]) { self.cues = cues }

    /// A probe event happened at `t` (phone clock).
    func notify(_ event: String, at t: Double) {
        let due: [Cue] = lock.withLock {
            guard cues.contains(where: { $0.on == event }) else { return [] }
            counts[event, default: 0] += 1
            let count = counts[event]!
            return cues.filter { $0.on == event && ($0.n == 0 || $0.n == count) }
        }
        for cue in due { HubLink.shared?.play(cue, trigger: event, eventTime: t) }
    }
}

/// The phone's own voice, heard by its own microphone (the loudspeaker is a
/// few centimetres away): when it really became audible after the first chunk
/// went to the player (`speech.audible`), and how long it was still audible
/// after playback ended (`speech.tail`; the microphone is unmuted 300 ms
/// after the end, so a longer tail could be captioned as the other person).
nonisolated enum OwnVoice {
    private static let lock = NSLock()
    nonisolated(unsafe) private static var firstSound: Double?
    nonisolated(unsafe) private static var lastStart = 0.0

    static func notify(_ event: String, at t: Double) {
        switch event {
        case "speech.first_sound":
            lock.withLock { firstSound = t }
            ClipTimeline.at(t + 1500) { audible(after: t) }
        case "speech.start":
            lock.withLock { lastStart = t }
        case "speech.end":
            let began = lock.withLock { firstSound }
            ClipTimeline.at(t + 1500) {
                // Another sentence started right away (a replay switch): no tail to measure.
                guard lock.withLock({ lastStart }) < t - 1 || lock.withLock({ lastStart }) > t + 900 else { return }
                tail(began: began, end: t)
            }
        default:
            break
        }
    }

    private static func median(_ values: [Double]) -> Double? {
        values.isEmpty ? nil : values.sorted()[values.count / 2]
    }

    private static func audible(after t: Double) {
        guard let base = median(MicProbe.levels(from: t - 700, to: t - 100).map(\.db)) else { return }
        let hit = MicProbe.levels(from: t - 100, to: t + 1500).first { $0.db > max(base + 15, -45) }
        SelfTest.mark("speech.audible", ["after_first_sound_ms": hit.map { ($0.t - t).rounded() } ?? NSNull(),
                                         "db": hit.map { ($0.db * 10).rounded() / 10 } ?? NSNull(),
                                         "baseline_db": (base * 10).rounded() / 10], at: hit?.t ?? t)
    }

    private static func tail(began: Double?, end: Double) {
        guard let began, began < end,
              let loud = MicProbe.levels(from: began, to: end).map(\.db).max() else { return }
        // Audible = within 20 dB of the voice's own peak.
        // Up to 0.9 s after: the other person's reply can start 1 s after (the scenarios).
        let last = MicProbe.levels(from: end - 200, to: end + 900).last { $0.db > loud - 20 }
        SelfTest.mark("speech.tail", ["after_end_ms": last.map { ($0.t + 20 - end).rounded() } ?? NSNull(),
                                      "voice_peak_db": (loud * 10).rounded() / 10], at: end)
    }
}

/// `clip.onset` / `clip.end` for a clip the Mac plays, on this phone's clock.
nonisolated enum ClipTimeline {
    static func follow(_ cue: RemoteCues.Cue, start: Double) {
        let onsetAt = start + cue.onsetMs
        let endAt = start + cue.endMs
        // Decide 300 ms after the onset: a chunk covering it has arrived by then if the mic was on.
        at(onsetAt + 300) { decide(cue, onsetAt: onsetAt, endAt: endAt) }
    }

    private static func decide(_ cue: RemoteCues.Cue, onsetAt: Double, endAt: Double) {
        if let first = MicProbe.captureStart {
            heard(cue, onsetAt: onsetAt, endAt: endAt, lost: max(0, first - onsetAt))
        } else if SelfTest.nowMs() > endAt {
            SelfTest.mark("clip.missed", ["clip": cue.name])
        } else {
            // The microphone isn't on (yet): the speech is lost until it is.
            at(SelfTest.nowMs() + 50) { decide(cue, onsetAt: onsetAt, endAt: endAt) }
        }
    }

    private static func heard(_ cue: RemoteCues.Cue, onsetAt: Double, endAt: Double, lost: Double) {
        if lost >= endAt - onsetAt {
            SelfTest.mark("clip.missed", ["clip": cue.name])
            return
        }
        SelfTest.mark("clip.onset", ["clip": cue.name, "lost_ms": lost.rounded()], at: onsetAt)
        // What the microphone picked up around the scheduled onset.
        if let sound = MicProbe.firstSound(from: onsetAt - 300, to: onsetAt + 500) {
            SelfTest.mark("clip.heard", ["clip": cue.name, "delta_ms": (sound.t - onsetAt).rounded(), "db": sound.db,
                                         "floor_db": sound.floor], at: onsetAt)
        } else if lost == 0 {
            SelfTest.mark("clip.heard", ["clip": cue.name, "delta_ms": NSNull(), "db": NSNull()], at: onsetAt)
        }
        at(endAt) {
            SelfTest.mark("clip.end", ["clip": cue.name, "peak_db": MicProbe.peak(from: onsetAt, to: endAt) as Any], at: endAt)
        }
    }

    /// Runs `work` at `t` ms on the phone's clock.
    static func at(_ t: Double, _ work: @escaping @Sendable () -> Void) {
        let ns = UInt64(max(t, SelfTest.nowMs()) * 1_000_000)
        DispatchQueue.global(qos: .userInitiated).asyncAfter(deadline: DispatchTime(uptimeNanoseconds: ns), execute: work)
    }
}

// MARK: - Microphone probe

/// Wraps the real microphone in device mode; passes everything through.
nonisolated final class MicProbe: AudioSource, @unchecked Sendable {
    static func wrap(_ source: AudioSource) -> AudioSource {
        guard DeviceSelfTest.isEnabled, source is MicrophoneSource else { return source }
        return MicProbe(wrapping: source)
    }

    private struct Shared {
        /// When the running capture's first sample was taken (phone ms); nil while off.
        var captureStart: Double?
        var sounds: [(t: Double, db: Double, floor: Double)] = []
        /// 20 ms windows: (time, level dBFS), last ~2 minutes.
        var levels: [(t: Double, db: Double)] = []
    }

    private static let shared = OSAllocatedUnfairLock<Shared>(uncheckedState: Shared())

    static var captureStart: Double? { shared.withLockUnchecked { $0.captureStart } }

    static func firstSound(from: Double, to: Double) -> (t: Double, db: Double, floor: Double)? {
        shared.withLockUnchecked { $0.sounds.first { $0.t >= from && $0.t <= to } }
    }

    /// The 20 ms window levels in [from, to] (phone ms).
    static func levels(from: Double, to: Double) -> [(t: Double, db: Double)] {
        shared.withLockUnchecked { s in s.levels.filter { $0.t >= from && $0.t <= to } }
    }

    static func peak(from: Double, to: Double) -> Double? {
        shared.withLockUnchecked { s in s.levels.filter { $0.t >= from && $0.t <= to }.map(\.db).max() }.map { ($0 * 10).rounded() / 10 }
    }

    private let inner: AudioSource
    private let lock = NSLock()
    private var startCalledAt = 0.0
    private var inputLatencyMs = 0.0
    private var chunks = 0
    private var sawData = false
    private var level = LevelTracker()

    private init(wrapping inner: AudioSource) { self.inner = inner }

    func start(onEvent: @escaping @Sendable (AudioCaptureEvent) -> Void) throws {
        let t0 = SelfTest.nowMs()
        let onMain = Thread.isMainThread
        lock.withLock {
            startCalledAt = t0
            chunks = 0
            sawData = false
            level = LevelTracker()
        }
        SelfTest.mark("mic.start", ["main": onMain], at: t0)
        do {
            try inner.start { [weak self] event in
                self?.observe(event)
                onEvent(event)
            }
        } catch {
            SelfTest.mark("mic.start_failed", ["error": "\(error)"])
            throw error
        }
        let t1 = SelfTest.nowMs()
        let session = AVAudioSession.sharedInstance()
        lock.withLock { inputLatencyMs = session.inputLatency * 1000 }
        // How long the caller (the main thread, on a press) was blocked starting the microphone.
        SelfTest.mark("mic.started", [
            "ms": (t1 - t0).rounded(), "main": onMain,
            "input_latency_ms": (session.inputLatency * 10_000).rounded() / 10,
            "output_latency_ms": (session.outputLatency * 10_000).rounded() / 10,
            "io_buffer_ms": (session.ioBufferDuration * 10_000).rounded() / 10,
            "sample_rate": session.sampleRate,
            "input": session.currentRoute.inputs.map(\.portType.rawValue).joined(separator: ","),
            "output": session.currentRoute.outputs.map(\.portType.rawValue).joined(separator: ","),
        ])
    }

    func stop() {
        inner.stop()
        Self.shared.withLockUnchecked { $0.captureStart = nil }
        let events = lock.withLock { level.finish(at: SelfTest.nowMs()) }
        for (name, fields, t) in events { SelfTest.mark(name, fields, at: t) }
        SelfTest.mark("audio.stop")
    }

    private func observe(_ event: AudioCaptureEvent) {
        switch event {
        case let .chunk(data):
            let now = SelfTest.nowMs()
            let samples: [Int16] = data.withUnsafeBytes { Array($0.bindMemory(to: Int16.self)) }
            let durationMs = Double(samples.count) / 16
            let allZero = !samples.contains { $0 != 0 }
            var marks: [(String, [String: Any], Double)] = []
            let (start, first, firstData) = lock.withLock { () -> (Double, Bool, Bool) in
                let start = now - durationMs - inputLatencyMs
                chunks += 1
                let firstData = !sawData && !allZero
                if firstData { sawData = true }
                return (start, chunks == 1, firstData)
            }
            if first {
                Self.shared.withLockUnchecked { $0.captureStart = start }
                let since = (now - lock.withLock { startCalledAt }).rounded()
                marks.append(("mic.first_chunk", ["since_start_ms": since, "audio_start": start, "zero": allZero,
                                                  "samples": samples.count], now))
                // Same name as the simulator's scripted microphone: cues wait on it.
                marks.append(("audio.start", [:], start))
            }
            if firstData {
                marks.append(("mic.first_data", ["since_start_ms": (start - lock.withLock { startCalledAt }).rounded()], start))
            }
            // 20 ms windows: level and sound onsets.
            var windows: [(t: Double, db: Double)] = []
            let window = 320
            var i = 0
            while i < samples.count {
                let end = min(i + window, samples.count)
                var sum = 0.0
                for k in i..<end {
                    let x = Double(samples[k]) / 32768
                    sum += x * x
                }
                let rms = (sum / Double(end - i)).squareRoot()
                let db = rms > 0 ? max(-120, 20 * log10(rms)) : -120
                windows.append((start + Double(i) / 16, db))
                i = end
            }
            let levelMarks = lock.withLock { windows.flatMap { level.push(db: $0.db, at: $0.t) } }
            Self.shared.withLockUnchecked { s in
                s.levels += windows
                if s.levels.count > 6000 { s.levels.removeFirst(s.levels.count - 6000) }
                for (name, fields, t) in levelMarks where name == "mic.sound_on" {
                    s.sounds.append((t, fields["db"] as? Double ?? 0, fields["floor_db"] as? Double ?? 0))
                }
                if s.sounds.count > 500 { s.sounds.removeFirst(s.sounds.count - 500) }
            }
            for (name, fields, t) in marks + levelMarks { SelfTest.mark(name, fields, at: t) }
        case .interrupted:
            SelfTest.mark("mic.interrupted")
        case .resumed:
            SelfTest.mark("mic.resumed")
        case let .failed(reason):
            SelfTest.mark("mic.failed", ["reason": reason])
        }
    }
}

/// Sound onsets in the microphone signal: a 20 ms window more than 12 dB
/// above the room's noise floor (and above -62 dBFS) for 40 ms starts a
/// sound; 300 ms within 6 dB of the floor ends it. The floor is the 10th
/// percentile of the last 3 s, so it follows the room (and the microphone's
/// automatic gain) instead of sticking at a level from before.
nonisolated struct LevelTracker {
    private var recent: [Double] = []
    private var on = false
    private var above = 0
    private var below = 0
    private var candidate = 0.0
    private var onsetAt = 0.0
    private var peak = -120.0

    private var floor: Double? {
        guard recent.count >= 5 else { return nil }
        let sorted = recent.sorted()
        return sorted[sorted.count / 10]
    }

    mutating func push(db: Double, at t: Double) -> [(String, [String: Any], Double)] {
        guard db > -119 else { return [] } // digital silence (the first buffers of a cold start)
        let current = floor
        recent.append(db)
        if recent.count > 150 { recent.removeFirst(recent.count - 150) }
        guard let current else { return [] }
        var out: [(String, [String: Any], Double)] = []
        if on {
            peak = max(peak, db)
            if db < current + 6 {
                below += 1
                if below >= 15 {
                    on = false
                    let end = t - Double(below - 1) * 20
                    out.append(("mic.sound_off", ["peak_db": (peak * 10).rounded() / 10, "ms": (end - onsetAt).rounded()], end))
                    below = 0
                }
            } else {
                below = 0
            }
            return out
        }
        if db > max(current + 12, -62) {
            if above == 0 { candidate = t }
            above += 1
            if above >= 2 {
                on = true
                onsetAt = candidate
                peak = db
                below = 0
                out.append(("mic.sound_on", ["db": (db * 10).rounded() / 10, "floor_db": (current * 10).rounded() / 10], candidate))
                above = 0
            }
        } else {
            above = 0
        }
        return out
    }

    mutating func finish(at t: Double) -> [(String, [String: Any], Double)] {
        guard on else { return [] }
        on = false
        return [("mic.sound_off", ["peak_db": (peak * 10).rounded() / 10, "ms": (t - onsetAt).rounded(), "cut": true], t)]
    }
}

// MARK: - Loopback reader for the UI test runner

/// `GET /events?name=&after=` → the probe lines (JSONL); `POST /log?label=`
/// → appends the runner's notes to `<label>.test.jsonl`; `GET /status`.
/// Binds 127.0.0.1 only.
nonisolated final class EventReader: @unchecked Sendable {
    static let shared = EventReader()
    private let queue = DispatchQueue(label: "catchline.selftest.reader")
    private var listener: NWListener?

    func start(port: UInt16) {
        let parameters = NWParameters.tcp
        parameters.allowLocalEndpointReuse = true
        parameters.requiredLocalEndpoint = .hostPort(host: .ipv4(.loopback), port: NWEndpoint.Port(rawValue: port)!)
        guard let listener = try? NWListener(using: parameters) else {
            SelfTest.mark("reader.failed", ["port": Int(port)])
            return
        }
        listener.newConnectionHandler = { [weak self] connection in self?.serve(connection) }
        listener.stateUpdateHandler = { state in
            if case let .failed(error) = state { SelfTest.mark("reader.failed", ["error": "\(error)"]) }
        }
        listener.start(queue: queue)
        self.listener = listener
    }

    private func serve(_ connection: NWConnection) {
        connection.start(queue: queue)
        receive(connection, Data())
    }

    private func receive(_ connection: NWConnection, _ buffer: Data) {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 1 << 20) { [weak self] data, _, done, error in
            guard let self else { return }
            var buffer = buffer
            if let data { buffer += data }
            if let request = Request(buffer) {
                self.respond(connection, request)
            } else if done || error != nil || buffer.count > 4 << 20 {
                connection.cancel()
            } else {
                self.receive(connection, buffer)
            }
        }
    }

    private struct Request {
        var method: String
        var path: String
        var query: [String: String]
        var body: Data

        init?(_ data: Data) {
            guard let headerEnd = data.firstRange(of: Data("\r\n\r\n".utf8)),
                  let head = String(data: data[..<headerEnd.lowerBound], encoding: .utf8) else { return nil }
            let lines = head.components(separatedBy: "\r\n")
            let parts = lines.first?.split(separator: " ") ?? []
            guard parts.count >= 2 else { return nil }
            var length = 0
            for line in lines.dropFirst() {
                let pair = line.split(separator: ":", maxSplits: 1).map { $0.trimmingCharacters(in: .whitespaces) }
                if pair.count == 2, pair[0].lowercased() == "content-length" { length = Int(pair[1]) ?? 0 }
            }
            let body = data[headerEnd.upperBound...]
            guard body.count >= length else { return nil }
            method = String(parts[0])
            let components = URLComponents(string: String(parts[1]))
            path = components?.path ?? String(parts[1])
            query = Dictionary((components?.queryItems ?? []).map { ($0.name, $0.value ?? "") }) { $1 }
            self.body = Data(body.prefix(length))
        }
    }

    private func respond(_ connection: NWConnection, _ request: Request) {
        var status = "200 OK"
        var body = Data()
        switch (request.method, request.path) {
        case ("GET", "/events"):
            body = events(name: request.query["name"].flatMap { $0.isEmpty ? nil : $0 },
                          after: Double(request.query["after"] ?? "") ?? 0)
        case ("POST", "/log"):
            appendTestLog(request.body, label: request.query["label"] ?? SelfTest.label ?? "test")
            body = Data("{}".utf8)
        case ("GET", "/status"):
            let status: [String: Any] = ["label": SelfTest.label ?? "", "hub": HubLink.shared?.isReady ?? false,
                                         "rtt_ms": HubLink.shared?.bestRoundTrip ?? NSNull(),
                                         "problem": (HubLink.shared?.problem).map { "\($0) [\(NetworkPath.summary)]" } ?? NSNull()]
            body = (try? JSONSerialization.data(withJSONObject: status)) ?? Data()
        default:
            status = "404 Not Found"
        }
        var head = "HTTP/1.1 \(status)\r\nContent-Length: \(body.count)\r\nConnection: close\r\n"
        head += "Content-Type: application/json\r\n\r\n"
        connection.send(content: Data(head.utf8) + body, completion: .contentProcessed { _ in connection.cancel() })
    }

    private func events(name: String?, after: Double) -> Data {
        guard let url = SelfTest.logURL, let data = try? Data(contentsOf: url) else { return Data() }
        var out = Data()
        for line in data.split(separator: UInt8(ascii: "\n")) where !line.isEmpty {
            guard let object = try? JSONSerialization.jsonObject(with: line) as? [String: Any] else { continue }
            if let name, object["e"] as? String != name { continue }
            if (object["t"] as? Double ?? 0) < after { continue }
            out += line
            out += Data("\n".utf8)
        }
        return out
    }

    private func appendTestLog(_ lines: Data, label: String) {
        guard let dir = SelfTest.logURL?.deletingLastPathComponent() else { return }
        let url = dir.appending(path: "\(label).test.jsonl")
        if !FileManager.default.fileExists(atPath: url.path) { FileManager.default.createFile(atPath: url.path, contents: nil) }
        guard let handle = try? FileHandle(forWritingTo: url) else { return }
        _ = try? handle.seekToEnd()
        var chunk = lines
        if chunk.last != UInt8(ascii: "\n") { chunk += Data("\n".utf8) }
        handle.write(chunk)
        try? handle.close()
    }
}
#endif
