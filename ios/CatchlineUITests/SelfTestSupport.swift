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

enum SelfTestEnv {
    static let env = ProcessInfo.processInfo.environment
    static var dir: String { env["SELFTEST_DIR"] ?? "/Volumes/zheli/devtools/selftest/last" }
    static var metricsDir: String { dir + "/metrics" }
    static var clipsDir: String { env["SELFTEST_CLIPS"] ?? "/Volumes/zheli/devtools/selftest/clips" }
    static var mock: String { env["SELFTEST_MOCK"] ?? "http://localhost:5180" }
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
        guard let data = FileManager.default.contents(atPath: path),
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
        return ["on": on, "n": n, "delay": delay, "clip": c.file, "name": c.name, "onset_ms": c.onsetMs, "end_ms": c.endMs]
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

    override func setUpWithError() throws {
        continueAfterFailure = false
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
            log("test.recognition", ["clip": name, "cer": cer, "text": text])
            XCTAssertLessThanOrEqual(cer, Self.maxCER,
                                     "\(name) recognized as “\(text)” (CER \(Int((cer * 100).rounded())) %), expected “\(clip.text)”")
        }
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
            "-CatchlineSelfTestDir", SelfTestEnv.metricsDir,
            "-CatchlineLocalMock", "YES",
            "-CatchlineMockURL", mock,
            "-AppleLanguages", "(\(SelfTestEnv.language))",
            "-AppleLocale", SelfTestEnv.language.hasPrefix("zh") ? "zh_CN" : "en_US",
        ]
        if reset { args += ["-CatchlineResetState", "YES"] }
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
        app.launchArguments = args + extra
        launchedAt = Self.nowMs()
        log("test.launch", ["reset": reset])
        app.launch()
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

    func events(_ name: String? = nil, after: Double = 0) -> [[String: Any]] {
        guard let data = FileManager.default.contents(atPath: metricsPath), let text = String(data: data, encoding: .utf8) else { return [] }
        return text.split(separator: "\n").compactMap { line in
            guard let obj = try? JSONSerialization.jsonObject(with: Data(line.utf8)) as? [String: Any] else { return nil }
            if let name, obj["e"] as? String != name { return nil }
            if (obj["t"] as? Double ?? 0) < after { return nil }
            return obj
        }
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
