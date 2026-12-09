import XCTest

/// Real iPhone only (tools/selftest/run.sh --device; docs/selftest/README.md,
/// phase 2): what the simulator can't show. The clips come out of the Mac's
/// speaker and reach the phone's own microphone through the air; every time
/// here is on the phone's clock.
final class DeviceTests: SelfTestCase {
    override func setUpWithError() throws {
        try XCTSkipUnless(SelfTestEnv.device, "real iPhone only (tools/selftest/run.sh --device)")
        try super.setUpWithError()
    }

    private func launchFaceToFace(cues: [Cue]) {
        launch(seed: Self.baseSeed.merging(["captionMode": "faceToFace", "sourceLang": "es"]) { $1 }, cues: cues)
        expectVisible("talkbar", timeout: 15, "talk bar")
    }

    /// Final speech the app got for the clip heard at `onset` (same window as
    /// the recognition check: up to the first endpoint / finalize after it ends).
    private func recognized(_ name: String, after t0: Double) -> (text: String, lost: Double, onset: Double)? {
        let all = events(after: t0)
        guard let i = all.firstIndex(where: { $0["e"] as? String == "clip.onset" && $0["clip"] as? String == name }),
              let onset = all[i]["t"] as? Double else { return nil }
        let end = all[i...].first { $0["e"] as? String == "clip.end" && $0["clip"] as? String == name }?["t"] as? Double ?? onset + 3000
        var text = ""
        for e in all[i...] {
            let t = e["t"] as? Double ?? 0
            if t > end + 8000 { break }
            guard e["e"] as? String == "tokens" else { continue }
            text += e["fs"] as? String ?? ""
            if t >= end, e["end"] != nil || e["fin"] != nil { break }
        }
        return (text, all[i]["lost_ms"] as? Double ?? 0, onset)
    }

    /// run_device.sh runs this before anything else: no speech is played into
    /// a room where people talk, and their words never reach the recognizer.
    /// The phone only measures how loud the room is.
    func testRoomIsQuiet() throws {
        launch(extra: ["-CatchlineRoomCheck", "8"])
        guard let check = waitForEvent("room.check", timeout: 20) else { return }
        try XCTSkipUnless(check["permission"] as? Bool == true, "no microphone permission yet: asked again after the first-use test")
        XCTAssertLessThan(check["loud_ms"] as? Double ?? .infinity, 400,
                          "the room isn't quiet (ms of sound well above the room's floor, in 7 s): \(check)")
    }

    /// Something plays in another app (Safari, from the Mac's hub). Opening
    /// CatchLine, also straight into face to face with its voice warming up,
    /// leaves it alone; listening stops it; Stop gives the audio back and it
    /// goes on by itself.
    func testOpeningTheAppLeavesMusicAlone() throws {
        let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")
        defer {
            closeTestPage(in: safari)
            safari.terminate()
        }
        let parts = (SelfTestEnv.env["SELFTEST_HUB"] ?? "").split(separator: "/", maxSplits: 1).map(String.init)
        guard parts.count == 2 else { return XCTFail("no hub") }
        safari.launch()
        // The USB address comes last and works whatever the phone's Wi-Fi settings are.
        let number = Int(Date.now.timeIntervalSince1970) % 1_000_000 // an old page may still be open
        let play = safari.webViews.buttons["PLAY \(number)"].firstMatch
        for host in parts[0].split(separator: ",").reversed() where !play.exists {
            XCUIDevice.shared.system.open(URL(string: "http://\(host)/\(parts[1])/music?\(number)")!)
            _ = play.waitForExistence(timeout: 10)
        }
        guard play.exists else { return XCTFail("Safari didn't open the hub's page") }
        play.tap()
        XCTAssertTrue(safari.webViews.buttons["PLAYING \(number)"].firstMatch.waitForExistence(timeout: 10), "Safari plays")
        Thread.sleep(forTimeInterval: 1)

        launch(seed: Self.baseSeed.merging(["captionMode": "faceToFace", "sourceLang": "es"]) { $1 }, extra: ["-CatchlineWatchOtherAudio", "YES"])
        expectVisible("talkbar", timeout: 15, "talk bar")
        Thread.sleep(forTimeInterval: 4) // the voice warms up meanwhile
        XCTAssertEqual(events("other.audio").map { $0["playing"] as? Bool }, [true], "opening the app must not stop other audio")

        let t0 = Self.nowMs()
        element("talkbar").tap()
        waitForEvent("ws.open", after: t0, timeout: 15)
        XCTAssertEqual(events("other.audio").last?["playing"] as? Bool, false, "listening takes the audio")
        let t1 = Self.nowMs()
        element("stop").tap()
        waitForEvent("captions.stopped", after: t1, timeout: 10)
        waitForEvent("other.audio", after: t1, timeout: 5) { $0["playing"] as? Bool == true }
        snap("music-goes-on")
    }

    /// Closes the page this test opened (by its title), no other tab.
    private func closeTestPage(in safari: XCUIApplication) {
        safari.activate()
        let overview = safari.buttons["TabOverviewButton"].firstMatch
        guard overview.waitForExistence(timeout: 5) else { return }
        overview.tap()
        let mine = safari.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'TabOverviewItemView' AND label == 'CatchLine self-test'")).firstMatch
        if mine.waitForExistence(timeout: 3) { mine.buttons.firstMatch.tap() }
        let done = safari.buttons["DoneButton"].firstMatch
        if done.waitForExistence(timeout: 2) { done.tap() }
    }

    /// Five sharp clicks (60 ms tone bursts) out of the Mac's speaker while the
    /// app listens: when the phone's microphone hears each one vs. when it was
    /// scheduled (`clip.heard`) is the whole chain's timing error (clock sync,
    /// the Mac's output latency, the phone's input, the 20 ms level windows).
    /// The report shows it next to the speech onsets it qualifies.
    func testClockCalibration() throws {
        let cues = [Cue(on: "audio.start", delay: 1.0, clip: "click")]
            + (1...4).map { Cue(on: "clip.end", n: $0, delay: 0.7, clip: "click") }
        launch(cues: cues)
        expectVisible("start", timeout: 15, "Start button").tap()
        let deadline = Date.now.addingTimeInterval(20)
        while Date.now < deadline, events("clip.heard").count < 5 { Thread.sleep(forTimeInterval: 0.5) }
        let deltas = events("clip.heard").compactMap { $0["delta_ms"] as? Double }
        log("test.calibration", ["deltas": deltas, "rtt_ms": events("clock.sync").compactMap { $0["rtt_ms"] as? Double }.min() ?? -1])
        XCTAssertGreaterThanOrEqual(deltas.count, 4, "the phone should hear the Mac's clicks: \(events("clip.heard"))")
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
    }

    /// Cold presses (not listening yet), the speech starting at different
    /// moments: at the touch and 0.3 s after it (what people do), and from as
    /// soon as to 0.4 s after the microphone delivers audio (the simulator's
    /// suspicion: speech within ~0.2 s of the microphone opening loses its
    /// first word). Each press is a fresh launch, so the microphone is cold.
    /// Asserted: the first word survives whenever the microphone was already on.
    func testColdPressFirstWord() throws {
        let clip = Clip.named("me_zh_station")
        let plans: [(trigger: String, delay: Double)] = [
            ("bar.down", 0.0), ("bar.down", 0.3),
            ("audio.start", 0.0), ("audio.start", 0.1), ("audio.start", 0.2), ("audio.start", 0.4),
        ]
        var failures: [String] = []
        for (i, plan) in plans.enumerated() {
            if i > 0 { app.terminate() }
            launchFaceToFace(cues: [Cue(on: plan.trigger, n: 1, delay: plan.delay, clip: clip.name)])
            Thread.sleep(forTimeInterval: 1.5) // past the launch's own busy moments
            let t0 = Self.nowMs()
            log("test.coldpress.begin", ["i": i, "trigger": plan.trigger, "delay": plan.delay])
            // Room for a slow microphone start, the delay and the sentence.
            element("talkbar").press(forDuration: 1.2 + plan.delay + clip.endMs / 1000 + 0.8)
            waitForEvent("speech.end", after: t0, timeout: 25)
            snap("cold-press-\(i + 1)")

            let down = events("bar.down", after: t0).first
            let touch = (down?["t"] as? Double ?? t0) - (down?["late_ms"] as? Double ?? 0)
            let started = events("mic.started", after: t0).first
            let firstChunk = events("mic.first_chunk", after: t0).first
            let audioStart = firstChunk?["audio_start"] as? Double
            let heard = recognized(clip.name, after: t0)
            let firstWord = heard?.text.contains("你好") ?? false
            var fields: [String: Any] = [
                "i": i, "trigger": plan.trigger, "delay": plan.delay,
                "mic_start_call_ms": started?["ms"] ?? NSNull(),
                "touch_to_first_audio_ms": audioStart.map { $0 - touch } ?? NSNull(),
                "first_word": firstWord, "text": heard?.text ?? "",
            ]
            if let heard {
                fields["onset_after_touch_ms"] = heard.onset - touch
                fields["onset_after_mic_ms"] = audioStart.map { heard.onset - $0 } ?? NSNull()
                fields["lost_ms"] = heard.lost
                fields["cer"] = Self.characterErrorRate(expected: clip.text, recognized: heard.text)
            }
            log("test.coldpress", fields)
            // Speech that started once the microphone was delivering must come through whole.
            if let heard, heard.lost == 0, !firstWord {
                failures.append("press \(i + 1) (\(plan.trigger) + \(plan.delay) s): speech began "
                    + "\(Int(audioStart.map { heard.onset - $0 } ?? -1)) ms after the microphone opened, heard “\(heard.text)”")
            }
            if heard == nil { failures.append("press \(i + 1): the clip was never heard (\(plan.trigger) + \(plan.delay) s)") }
            stopListeningIfNeeded()
        }
        XCTAssertTrue(failures.isEmpty, "first word lost although the microphone was on: \(failures)")
    }

    /// The phone reads my sentence aloud from its loudspeaker, right next to
    /// its own microphone: that voice must never come back as a caption (the
    /// app mutes the microphone while it speaks, plus a 300 ms tail). Nobody
    /// else talks here, so any new speech after the phone started is an echo.
    func testOwnVoiceIsNotCaptioned() throws {
        launchFaceToFace(cues: [Cue(on: "bar.down", n: 2, delay: 0.4, clip: "me_zh_price")]) // n 2: the first touch is the tap
        let t0 = Self.nowMs()
        element("talkbar").tap() // listening first: a warm hold
        waitForEvent("ws.open", after: t0, timeout: 15)
        Thread.sleep(forTimeInterval: 1.0)
        let t1 = Self.nowMs()
        log("test.hold", ["clip": "me_zh_price"])
        element("talkbar").press(forDuration: Clip.named("me_zh_price").holdSeconds())
        let request = waitForEvent("speech.requested", after: t1, timeout: 15)
        let start = waitForEvent("speech.start", after: t1, timeout: 15)
        let end = waitForEvent("speech.end", after: t1, timeout: 25)
        Thread.sleep(forTimeInterval: 6) // anything the phone's voice set off has arrived by now
        let sample = captions()
        attach([sample], name: "rows-after-own-voice")
        snap("after-own-voice")

        let spokeAt = start?["t"] as? Double ?? t1
        let spoken = request?["text"] as? String ?? ""
        // Final speech after the phone began to speak, other than the tail of my own sentence.
        let later = events("tokens", after: spokeAt).compactMap { $0["fs"] as? String }
            .filter { !$0.trimmingCharacters(in: .whitespacesAndNewlines.union(.punctuationCharacters)).isEmpty }
        // Rows: mine is the Spanish big over my Chinese small; Chinese big over Latin small is "theirs".
        var theirs: [String] = []
        let lines = sample.lines
        for (i, line) in lines.enumerated() where line.kind == "caption.big" && Script.hasCJK(line.text) {
            if i + 1 < lines.count, lines[i + 1].kind == "caption.small", Script.isLatin(lines[i + 1].text) {
                theirs.append(lines[i + 1].text)
            }
        }
        let sounds = events("mic.sound_on", after: spokeAt)
        let lastOff = events("mic.sound_off", after: spokeAt).last
        log("test.echo", ["spoken": spoken, "later_speech": later, "their_rows": theirs,
                          "speech_start": spokeAt, "speech_end": end?["t"] ?? NSNull(),
                          "first_sound_on": sounds.first?["t"] ?? NSNull(), "last_sound_off": lastOff?["t"] ?? NSNull()])
        XCTAssertTrue(theirs.isEmpty, "the phone's own voice became a caption row: \(theirs) (it said “\(spoken)”)")
        XCTAssertTrue(later.isEmpty, "speech was recognized after the phone started speaking (nobody else talked): \(later)")
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
    }
}
