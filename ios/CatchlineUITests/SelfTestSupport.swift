import Network
import XCTest

// Shared plumbing for the self-test scenarios (docs/selftest/README.md).
//
// The app is launched with Debug-only arguments (ios/Catchline/Debug/SelfTest.swift):
// a fresh state, seeded settings, a scripted audio feed and the metrics probe,
// which writes JSON lines to a host folder the test reads back to wait on
// what the app did (stream open, first sound…).
//
// tools/selftest/run.sh passes these through `TEST_RUNNER_…` variables:
//   SELFTEST_DIR         where metrics and scenario files go
//   SELFTEST_CLIPS       the clips folder (manifest.json from make_clips.py)
//   SELFTEST_MOCK        mock API with a large quota
//   SELFTEST_MOCK_EMPTY  mock API whose quota has run out (paywall scenario)
//   SELFTEST_LANG        UI language (zh-Hans by default)
//   SELFTEST_GALLERY     1: run the screenshot gallery too
//
// On a real iPhone (run.sh --device, phase 2) the runner is an app on the
// phone: it can't read Mac paths, and the app can't read its files. So:
//   SELFTEST_DEVICE=1    device mode
//   SELFTEST_HUB         the Mac's hub (tools/selftest/device_hub.py) as
//                        <address>:<port>[,<address>:<port>…]/<token> (Wi-Fi, then USB),
//                        no "http://": on a real iPhone "//" in a value arrives as "/"
//   SELFTEST_RUN         this run's id: the app logs to Documents/SelfTest/<run>/
//   SELFTEST_MANIFEST    the clips' manifest.json, inline
//   SELFTEST_READER_PORT the app's loopback port the events are read from (5199)
// Seeds and cues go to the app inline (base64 launch arguments); the clips
// play out of the Mac's speaker; the app's events come back over loopback.

enum SelfTestEnv {
    static let env = ProcessInfo.processInfo.environment
    static var device: Bool { env["SELFTEST_DEVICE"] == "1" }
    /// The hub's URL; it is the mock API too.
    static var hub: String { "http://" + (env["SELFTEST_HUB"] ?? "") }
    static var run: String { env["SELFTEST_RUN"] ?? "last" }
    static var readerPort: UInt16 { UInt16(env["SELFTEST_READER_PORT"] ?? "") ?? 5199 }
    static var dir: String {
        device ? NSTemporaryDirectory() + "selftest/" + run : env["SELFTEST_DIR"] ?? "/Volumes/zheli/devtools/selftest/last"
    }
    static var metricsDir: String { dir + "/metrics" }
    static var clipsDir: String { env["SELFTEST_CLIPS"] ?? "/Volumes/zheli/devtools/selftest/clips" }
    static var mock: String { device ? hub : env["SELFTEST_MOCK"] ?? "http://localhost:5180" }
    static var mockEmpty: String { env["SELFTEST_MOCK_EMPTY"] ?? "http://localhost:5181" }
    static var language: String { env["SELFTEST_LANG"] ?? "zh-Hans" }
    static var gallery: Bool { env["SELFTEST_GALLERY"] == "1" }
    /// Tag for screenshot names (device / variant), set by run.sh.
    static var variant: String { env["SELFTEST_VARIANT"] ?? "main" }
}

/// One speech clip from manifest.json.
struct Clip {
    let name: String
    let file: String
    let durationMs: Double
    let onsetMs: Double
    let endMs: Double
    let text: String

    static let all: [String: Clip] = {
        let path = SelfTestEnv.clipsDir + "/manifest.json"
        let inline = SelfTestEnv.env["SELFTEST_MANIFEST"].map { Data($0.utf8) }
        guard let data = SelfTestEnv.device ? inline : FileManager.default.contents(atPath: path),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: [String: Any]] else { return [:] }
        var clips: [String: Clip] = [:]
        for (name, c) in json {
            clips[name] = Clip(name: name, file: c["file"] as? String ?? "", durationMs: c["duration_ms"] as? Double ?? 0,
                               onsetMs: c["onset_ms"] as? Double ?? 0, endMs: c["end_ms"] as? Double ?? 0,
                               text: c["text"] as? String ?? "")
        }
        return clips
    }()

    static func named(_ name: String) -> Clip {
        guard let clip = all[name] else { fatalError("clip \(name) missing: run tools/selftest/make_clips.py") }
        return clip
    }

    /// How long to hold the talk bar for this clip, started `delay` after touch down.
    func holdSeconds(delay: Double = 0.4) -> Double { delay + endMs / 1000 + 0.8 }
}

/// A trigger in the app's scripted audio feed (see ScenarioFeed).
struct Cue {
    var on: String
    var n: Int = 1
    var delay: Double = 0
    var clip: String

    var json: [String: Any] {
        let c = Clip.named(clip)
        return ["on": on, "n": n, "delay": delay, "clip": c.file, "name": c.name, "onset_ms": c.onsetMs, "end_ms": c.endMs,
                "duration_ms": c.durationMs]
    }
}

/// One caption line on screen (`caption.big`, `caption.small`, `caption.placeholder`).
struct CaptionLine {
    let kind: String
    let text: String
    let y: CGFloat
}

/// What the caption list showed at one moment, top to bottom.
struct CaptionSample {
    let t: Double
    let lines: [CaptionLine]
    var big: [String] { lines.filter { $0.kind == "caption.big" }.map(\.text) }
    var small: [String] { lines.filter { $0.kind == "caption.small" }.map(\.text) }
    var placeholders: Int { lines.filter { $0.kind == "caption.placeholder" }.count }
}

enum Script {
    static func hasCJK(_ s: String) -> Bool {
        s.unicodeScalars.contains { (0x4E00...0x9FFF).contains($0.value) || (0x3400...0x4DBF).contains($0.value) }
    }

    static func latinLetters(_ s: String) -> Int {
        s.unicodeScalars.filter { CharacterSet.letters.contains($0) && $0.value < 0x0250 }.count
    }

    /// Mostly Latin letters and no Chinese: Spanish / English text.
    static func isLatin(_ s: String) -> Bool { !hasCJK(s) && latinLetters(s) >= 3 }
}

@MainActor
class SelfTestCase: XCTestCase {
    var app = XCUIApplication()
    private var shot = 0
    private var launchedAt = 0.0

    /// "<Class>.<test>": names the metrics file and the screenshots.
    var label: String {
        let raw = name.replacingOccurrences(of: "-[", with: "").replacingOccurrences(of: "]", with: "")
        let parts = raw.split(separator: " ")
        return parts.count == 2 ? "\(parts[0]).\(parts[1])" : raw
    }

    static func nowMs() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1_000_000 }

    /// Real iPhone: the app heard speech that nobody played. Someone is talking
    /// in the room: the rest of the run is skipped (run_device.sh then throws
    /// the run's logs away).
    private static var someoneElseIsTalking = false

    override func setUpWithError() throws {
        try XCTSkipIf(Self.someoneElseIsTalking, "someone is talking in the room: nothing more is played")
        continueAfterFailure = false
        // On a real iPhone this is the runner's own scratch folder (the app's log is in its container).
        try FileManager.default.createDirectory(atPath: SelfTestEnv.metricsDir, withIntermediateDirectories: true)
        // A fresh log per test run.
        try? FileManager.default.removeItem(atPath: metricsPath)
        try? FileManager.default.removeItem(atPath: testLogPath)
        XCUIDevice.shared.orientation = .portrait
    }

    override func tearDownWithError() throws {
        checkRecognition()
        if (testRun?.totalFailureCount ?? 0) > 0 {
            snap("at-failure")
        }
        if app.state == .runningForeground || app.state == .runningBackground {
            stopListeningIfNeeded()
            flushDeviceLog()
            app.terminate()
        }
    }

    // MARK: - Recognition accuracy (build 10)

    /// Highest character error rate accepted for a clip's recognized text.
    /// Clean synthetic speech measures 0–10 %; the build-10 regression this
    /// guards against ("非常感谢你的帮助" → "会从短线里的帮助") was 33–40 %.
    static let maxCER = 0.25

    /// Every clip the app heard in full must come back close to its script
    /// (sentences.json): the final speech from its onset up to the first
    /// endpoint / finalize answer after it ends. Clips cut short by a stop or
    /// a mode switch are skipped. Logged as `test.recognition` for the report.
    func checkRecognition() {
        let all = events()
        for (index, onset) in all.enumerated() where onset["e"] as? String == "clip.onset" {
            guard let name = onset["clip"] as? String, let clip = Clip.all[name], !clip.text.isEmpty,
                  let t0 = onset["t"] as? Double else { continue }
            let later = all[(index + 1)...]
            guard let endEvent = later.first(where: { $0["e"] as? String == "clip.end" && $0["clip"] as? String == name }),
                  let tEnd = endEvent["t"] as? Double else { continue }
            let interrupted = later.contains { e in
                let t = e["t"] as? Double ?? 0
                return t <= tEnd && ["captions.stop_requested", "mode.switch"].contains(e["e"] as? String ?? "")
            }
            if interrupted { continue }
            let nextOnset = later.first { $0["e"] as? String == "clip.onset" }?["t"] as? Double ?? .infinity
            let until = min(nextOnset, tEnd + 8000)
            var text = ""
            for e in later {
                let t = e["t"] as? Double ?? 0
                if t > until { break }
                guard e["e"] as? String == "tokens", t >= t0 else { continue }
                text += e["fs"] as? String ?? ""
                if t >= tEnd, e["end"] != nil || e["fin"] != nil { break }
            }
            let cer = Self.characterErrorRate(expected: clip.text, recognized: text)
            let lost = onset["lost_ms"] as? Double ?? 0
            if SelfTestEnv.device, Self.isSomeoneElse(expected: clip.text, recognized: text) {
                // Not logged, and nothing kept here on the phone: these are somebody's words.
                Self.someoneElseIsTalking = true
                try? FileManager.default.removeItem(atPath: SelfTestEnv.dir)
                // Printed, not only failed: a test that already failed doesn't report
                // another failure, and run_device.sh has to see this.
                let what = "SOMEONE ELSE IS TALKING: \(text.count) characters came back for \(name) "
                    + "(\(clip.text.count) characters, CER \(Int(cer * 100)) %)"
                print(what)
                return XCTFail(what)
            }
            log("test.recognition", ["clip": name, "cer": cer, "text": text, "lost_ms": lost])
            guard recognitionChecked(lostMs: lost) else { continue }
            let note = lost > 0 ? " — the first \(Int(lost)) ms were said before the microphone was on" : ""
            XCTAssertLessThanOrEqual(cer, Self.maxCER,
                                     "\(name) recognized as “\(text)” (CER \(Int((cer * 100).rounded())) %), expected “\(clip.text)”\(note)")
        }
    }

    /// Whether a clip's recognition is asserted. On a real iPhone it's logged
    /// and reported but not asserted: through the air (the Mac's small speaker,
    /// a synthetic voice, the room) the same Chinese sentence came back at
    /// 0–64 % CER from run to run, so a threshold there tests the room, not the
    /// app. The simulator's clean feed keeps the 25 % check.
    func recognitionChecked(lostMs: Double) -> Bool { !SelfTestEnv.device }

    /// Speech nobody played. Not a clip heard badly: in a quiet room the short
    /// Chinese clips (11–16 characters) can come back as another sentence of
    /// about the same length. And not one that wasn't heard at all: that would
    /// be a bug of the app's, and its logs are needed.
    static func isSomeoneElse(expected: String, recognized: String) -> Bool {
        recognized.filter(\.isLetter).count >= 30 && characterErrorRate(expected: expected, recognized: recognized) > 0.9
    }

    /// Levenshtein distance over characters, ignoring case, spaces and
    /// punctuation, divided by the expected length.
    static func characterErrorRate(expected: String, recognized: String) -> Double {
        func norm(_ s: String) -> [Character] {
            Array(s.lowercased().filter { !$0.isWhitespace && !$0.isPunctuation && !$0.isSymbol })
        }
        let a = norm(expected), b = norm(recognized)
        guard !a.isEmpty else { return 0 }
        var previous = Array(0...b.count)
        for i in 1...a.count {
            var current = [i] + Array(repeating: 0, count: b.count)
            for j in stride(from: 1, through: b.count, by: 1) {
                current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (a[i - 1] == b[j - 1] ? 0 : 1))
            }
            previous = current
        }
        return Double(previous[b.count]) / Double(a.count)
    }

    var metricsPath: String { "\(SelfTestEnv.metricsDir)/\(label).jsonl" }
    var testLogPath: String { "\(SelfTestEnv.metricsDir)/\(label).test.jsonl" }

    // MARK: - Launch

    /// Settings most scenarios start from: languages done, chooser seen,
    /// translating into Chinese, the system voice.
    nonisolated(unsafe) static let baseSeed: [String: Any] = [
        "onboarded": true, "modeChooserShown": true, "targetLang": "zh", "sourceLang": "auto",
        "sourceTipAnswered": true, "speechEngine": "system", "captionMode": "captions",
    ]

    /// Launches the app. `seed` nil = nothing seeded (a true first launch
    /// when `reset`). `cues`: the scripted audio for this launch.
    func launch(reset: Bool = true, seed: [String: Any]? = baseSeed, cues: [Cue] = [], mock: String = SelfTestEnv.mock,
                extra: [String] = []) {
        app = XCUIApplication()
        var args = [
            "-CatchlineSelfTestLabel", label,
            "-CatchlineSelfTestDir", SelfTestEnv.device ? "SelfTest/\(SelfTestEnv.run)" : SelfTestEnv.metricsDir,
            "-CatchlineLocalMock", "YES",
            "-AppleLanguages", "(\(SelfTestEnv.language))",
            "-AppleLocale", SelfTestEnv.language.hasPrefix("zh") ? "zh_CN" : "en_US",
        ]
        if reset { args += ["-CatchlineResetState", "YES"] }
        if SelfTestEnv.device {
            // Inline: the app on the phone can't read the runner's files. Base64url:
            // a real iPhone's launch turns "//" into "/" (http://… arrived as http:/…).
            // The hub is the mock API too.
            args += ["-CatchlineSelfTestHub", Self.base64url(Data(SelfTestEnv.hub.utf8)),
                     "-CatchlineSelfTestReaderPort", "\(SelfTestEnv.readerPort)"]
            if reset, let seed { args += ["-CatchlineSeedJSON", Self.base64(seed)] }
            if !cues.isEmpty { args += ["-CatchlineRemoteCues", Self.base64(["cues": cues.map(\.json)])] }
        } else {
            args += ["-CatchlineMockURL", mock]
            if reset, let seed {
                let path = "\(SelfTestEnv.dir)/scenarios/\(label).seed.json"
                write(seed, to: path)
                args += ["-CatchlineSeed", path]
            }
            if !cues.isEmpty {
                let path = "\(SelfTestEnv.dir)/scenarios/\(label).\(Int(Self.nowMs())).cues.json"
                write(["cues": cues.map(\.json)], to: path)
                args += ["-CatchlineScenario", path]
            }
        }
        app.launchArguments = args + extra
        launchedAt = Self.nowMs()
        log("test.launch", ["reset": reset])
        app.launch()
        if SelfTestEnv.device { awaitDeviceLink() }
    }

    static func base64(_ object: Any) -> String {
        base64url(try! JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
    }

    static func base64url(_ data: Data) -> String {
        data.base64EncodedString().replacingOccurrences(of: "+", with: "-").replacingOccurrences(of: "/", with: "_")
            .replacingOccurrences(of: "=", with: "")
    }

    // MARK: - Real iPhone (phase 2)

    /// Waits until the app reaches the Mac's hub (and the clock is synced).
    /// The first time after install, iOS asks whether CatchLine may use the
    /// local network (the hub is on it): allowed here, like the microphone.
    func awaitDeviceLink(timeout: Double = 25) {
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let deadline = Date.now.addingTimeInterval(timeout)
        var lastStatus = "no answer from the app"
        while Date.now < deadline {
            if let data = Loopback.request("GET", "/status", port: SelfTestEnv.readerPort),
               let status = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
                if status["hub"] as? Bool == true {
                    flushDeviceLog()
                    return
                }
                lastStatus = "app up, hub not reached yet: \(status["problem"] as? String ?? "?")"
            }
            let alert = springboard.alerts.firstMatch
            if alert.exists {
                let text = ([alert.label] + alert.staticTexts.allElementsBoundByIndex.map(\.label)).joined(separator: " ")
                if ["local network", "本地网络", "局域网", "區域網路", "本機網路"].contains(where: { text.localizedCaseInsensitiveContains($0) }) {
                    snap("local-network-prompt")
                    let allow = alert.buttons.matching(NSPredicate(format: "label IN %@", ["Allow", "允许", "允許", "好", "OK"])).firstMatch
                    (allow.exists ? allow : alert.buttons.element(boundBy: alert.buttons.count - 1)).tap()
                    log("test.local_network_allowed")
                }
            }
            Thread.sleep(forTimeInterval: 0.3)
        }
        XCTFail("the app didn't reach the Mac's hub in \(Int(timeout)) s (\(lastStatus)): same Wi-Fi? local network allowed?")
    }

    /// Notes waiting for the app (the runner can't write where the Mac collects them).
    private var pendingDeviceLog: [Data] = []

    func flushDeviceLog() {
        guard SelfTestEnv.device, !pendingDeviceLog.isEmpty else { return }
        let body = pendingDeviceLog.reduce(Data()) { $0 + $1 + Data("\n".utf8) }
        let query = "/log?label=" + (label.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? label)
        if Loopback.request("POST", query, body: body, port: SelfTestEnv.readerPort) != nil {
            pendingDeviceLog = []
        }
    }

    private func write(_ object: Any, to path: String) {
        try? FileManager.default.createDirectory(atPath: (path as NSString).deletingLastPathComponent, withIntermediateDirectories: true)
        let data = try! JSONSerialization.data(withJSONObject: object, options: [.prettyPrinted, .sortedKeys])
        FileManager.default.createFile(atPath: path, contents: data)
    }

    // MARK: - Evidence

    /// A screenshot kept in the result bundle (and logged with its time).
    func snap(_ step: String) {
        shot += 1
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        // No dots: the result bundle treats the part after one as an extension.
        attachment.name = String(format: "%@__%@__%02d-%@", SelfTestEnv.variant, label.replacingOccurrences(of: ".", with: "~"), shot, step)
        attachment.lifetime = .keepAlways
        add(attachment)
        log("test.snap", ["step": step, "n": shot])
    }

    /// Notes for the report: one JSON line in `<label>.test.jsonl`.
    func log(_ event: String, _ fields: [String: Any] = [:]) {
        var line = fields
        line["t"] = Self.nowMs()
        line["e"] = event
        guard let data = try? JSONSerialization.data(withJSONObject: line, options: [.sortedKeys]) else { return }
        if SelfTestEnv.device {
            // Into the app's folder (pulled to the Mac after the run), via loopback.
            pendingDeviceLog.append(data)
            flushDeviceLog()
        }
        if !FileManager.default.fileExists(atPath: testLogPath) { FileManager.default.createFile(atPath: testLogPath, contents: nil) }
        if let handle = FileHandle(forWritingAtPath: testLogPath) {
            handle.seekToEndOfFile()
            handle.write(data + Data("\n".utf8))
            try? handle.close()
        }
    }

    /// Known app bug: the check still runs, a failure is reported as expected.
    /// Checks that hit a known app bug (tools/selftest/known_issues.json):
    /// they still run; a failure inside is reported as expected, a pass too.
    func knownIssue(_ reason: String, _ body: () -> Void) {
        log("test.known_issue", ["reason": reason])
        XCTExpectFailure(reason, options: .nonStrict(), failingBlock: body)
    }

    // MARK: - App events (the metrics probe)

    /// The app's events, in time order (a real iPhone logs some, e.g.
    /// `clip.onset`, a moment after the time they carry).
    func events(_ name: String? = nil, after: Double = 0) -> [[String: Any]] {
        let raw: Data?
        if SelfTestEnv.device {
            var query = "/events?after=\(after)"
            if let name { query += "&name=" + (name.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? name) }
            raw = Loopback.request("GET", query, port: SelfTestEnv.readerPort)
        } else {
            raw = FileManager.default.contents(atPath: metricsPath)
        }
        guard let data = raw, let text = String(data: data, encoding: .utf8) else { return [] }
        let all: [[String: Any]] = text.split(separator: "\n").compactMap { line in
            guard let obj = try? JSONSerialization.jsonObject(with: Data(line.utf8)) as? [String: Any] else { return nil }
            if let name, obj["e"] as? String != name { return nil }
            if (obj["t"] as? Double ?? 0) < after { return nil }
            return obj
        }
        return all.enumerated().sorted { a, b in
            let ta = a.element["t"] as? Double ?? 0, tb = b.element["t"] as? Double ?? 0
            return ta != tb ? ta < tb : a.offset < b.offset
        }.map(\.element)
    }

    @discardableResult
    func waitForEvent(_ name: String, after: Double = 0, timeout: Double, where match: ([String: Any]) -> Bool = { _ in true },
                      file: StaticString = #filePath, line: UInt = #line) -> [String: Any]? {
        let deadline = Date.now.addingTimeInterval(timeout)
        while Date.now < deadline {
            if let e = events(name, after: after).first(where: match) { return e }
            Thread.sleep(forTimeInterval: 0.2)
        }
        XCTFail("app event \(name) didn't happen within \(timeout) s", file: file, line: line)
        return nil
    }

    func clipEvent(_ event: String, _ clip: String, after: Double = 0, timeout: Double) -> [String: Any]? {
        waitForEvent(event, after: after, timeout: timeout) { $0["clip"] as? String == clip }
    }

    /// Waits on the app clock until `t` (ms) has passed.
    func wait(untilMs t: Double) {
        let delay = (t - Self.nowMs()) / 1000
        if delay > 0 { Thread.sleep(forTimeInterval: delay) }
    }

    // MARK: - Screen

    func L(_ key: String, _ args: CVarArg...) -> String {
        let base = Bundle(for: SelfTestCase.self)
        let code = SelfTestEnv.language
        let bundle = [code, code.components(separatedBy: "-").first ?? code]
            .compactMap { base.path(forResource: $0, ofType: "lproj") }
            .compactMap(Bundle.init(path:)).first ?? base
        let format = bundle.localizedString(forKey: key, value: key, table: "Localizable")
        return args.isEmpty ? format : String(format: format, arguments: args)
    }

    /// A language's name as the app shows it in the UI language ("西班牙语").
    func languageName(_ code: String) -> String {
        Locale(identifier: SelfTestEnv.language).localizedString(forLanguageCode: code)?.localizedCapitalized ?? code
    }

    func element(_ id: String) -> XCUIElement {
        app.descendants(matching: .any).matching(identifier: id).firstMatch
    }

    @discardableResult
    func expectVisible(_ id: String, timeout: Double = 10, _ what: String? = nil, file: StaticString = #filePath, line: UInt = #line) -> XCUIElement {
        let e = element(id)
        XCTAssertTrue(e.waitForExistence(timeout: timeout), "\(what ?? id) not on screen", file: file, line: line)
        return e
    }

    func waitGone(_ e: XCUIElement, timeout: Double) -> Bool {
        let gone = expectation(for: NSPredicate(format: "exists == false"), evaluatedWith: e)
        return XCTWaiter.wait(for: [gone], timeout: timeout) == .completed
    }

    /// The caption lines on screen, top to bottom, in one round trip.
    func captions() -> CaptionSample {
        var lines: [CaptionLine] = []
        if let root = try? app.snapshot() {
            func visit(_ s: XCUIElementSnapshot) {
                if s.identifier.hasPrefix("caption.") {
                    lines.append(CaptionLine(kind: s.identifier, text: s.label, y: s.frame.minY))
                }
                s.children.forEach(visit)
            }
            visit(root)
        }
        return CaptionSample(t: Self.nowMs(), lines: lines.sorted { $0.y < $1.y })
    }

    /// Samples the captions every ~0.3 s until `untilMs`.
    func sampleCaptions(untilMs: Double) -> [CaptionSample] {
        var samples: [CaptionSample] = []
        while Self.nowMs() < untilMs {
            samples.append(captions())
            Thread.sleep(forTimeInterval: 0.3)
        }
        return samples
    }

    /// Keeps the sampled caption states with the result (for "no flip" checks).
    func attach(_ samples: [CaptionSample], name: String) {
        let text = samples.map { s in
            String(format: "%.0f ", s.t) + s.lines.map { "[\($0.kind.replacingOccurrences(of: "caption.", with: ""))] \($0.text)" }.joined(separator: " | ")
        }.joined(separator: "\n")
        let a = XCTAttachment(string: text)
        a.name = "\(SelfTestEnv.variant)__\(label.replacingOccurrences(of: ".", with: "~"))__\(name)"
        a.lifetime = .keepAlways
        add(a)
    }

    func modeSegment(_ key: String) -> XCUIElement {
        app.segmentedControls["modePicker"].buttons[L(key)]
    }

    func stopListeningIfNeeded() {
        // Asked of the app's log, not of the button: right after a Stop it can
        // still be in a snapshot and gone when it's tapped.
        let all = events()
        func last(_ name: String) -> Double { all.last { $0["e"] as? String == name }?["t"] as? Double ?? 0 }
        guard last("captions.start_requested") > last("captions.stopped") else { return }
        let stop = element("stop")
        if stop.exists, stop.isHittable {
            stop.tap()
            _ = waitGone(stop, timeout: 8)
        }
    }

    /// The row speaker buttons (not the face-to-face Stop next to the bar).
    var rowSpeakerButtons: XCUIElementQuery {
        app.buttons.matching(NSPredicate(format: "identifier != 'stop' AND (label == %@ OR label == %@)", L("Play Again"), L("Stop")))
    }

    func rowButtonsPlaying() -> Int {
        app.buttons.matching(NSPredicate(format: "identifier != 'stop' AND label == %@", L("Stop"))).count
    }
}

/// Blocking HTTP over loopback to the app's EventReader (real iPhone only).
/// Network framework rather than URLSession: App Transport Security doesn't
/// apply to it, and the runner has no exceptions of its own.
enum Loopback {
    /// The response body for a 200, nil otherwise (the app not up, timeout…).
    static func request(_ method: String, _ path: String, body: Data = Data(), port: UInt16, timeout: Double = 3) -> Data? {
        let call = Call(port: port)
        let head = "\(method) \(path) HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: \(body.count)\r\nConnection: close\r\n\r\n"
        guard let response = call.run(Data(head.utf8) + body, timeout: timeout),
              let split = response.firstRange(of: Data("\r\n\r\n".utf8)),
              let status = String(data: response[..<split.lowerBound], encoding: .utf8),
              status.hasPrefix("HTTP/1.1 200") else { return nil }
        return Data(response[split.upperBound...])
    }

    private final class Call: @unchecked Sendable {
        private let connection: NWConnection
        private let queue = DispatchQueue(label: "selftest.loopback")
        private let done = DispatchSemaphore(value: 0)
        private var received = Data() // on `queue`

        init(port: UInt16) {
            connection = NWConnection(host: "127.0.0.1", port: NWEndpoint.Port(rawValue: port)!, using: .tcp)
        }

        func run(_ request: Data, timeout: Double) -> Data? {
            connection.stateUpdateHandler = { [self] state in
                switch state {
                case .ready:
                    connection.send(content: request, completion: .contentProcessed { [self] _ in receive() })
                case .failed, .waiting:
                    done.signal()
                default:
                    break
                }
            }
            connection.start(queue: queue)
            let finished = done.wait(timeout: .now() + timeout) == .success
            connection.cancel()
            return finished ? queue.sync { received } : nil
        }

        private func receive() {
            connection.receive(minimumIncompleteLength: 1, maximumLength: 1 << 20) { [self] data, _, complete, error in
                if let data { received += data }
                if complete || error != nil { done.signal() } else { receive() }
            }
        }
    }
}
