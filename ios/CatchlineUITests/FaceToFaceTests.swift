import XCTest

/// Face to Face (docs/face-to-face/requirements.md F2F-01…07): hold the bar,
/// speak Chinese, release → the phone says it in Spanish (system voice); the
/// other person's Spanish is captioned with the Chinese translation big.
final class FaceToFaceTests: SelfTestCase {
    private func launchFaceToFace(their: String, cues: [Cue], seed extra: [String: Any] = [:], reset: Bool = true) {
        launch(reset: reset, seed: Self.baseSeed.merging(["captionMode": "faceToFace", "sourceLang": their]) { $1 }.merging(extra) { $1 },
               cues: cues)
        expectVisible("talkbar", timeout: 15, "talk bar")
    }

    /// Hold the bar through `clip` (it starts 0.4 s after the touch).
    private func hold(_ clip: String) -> Double {
        let t = Self.nowMs()
        log("test.hold", ["clip": clip])
        element("talkbar").press(forDuration: Clip.named(clip).holdSeconds())
        return t
    }

    /// The newest row whose big line matches `big` and small line matches `small`.
    private func row(big: (String) -> Bool, small: (String) -> Bool, in sample: CaptionSample) -> (String, String)? {
        let lines = sample.lines
        for (i, line) in lines.enumerated() where line.kind == "caption.big" && big(line.text) {
            if i + 1 < lines.count, lines[i + 1].kind == "caption.small", small(lines[i + 1].text) {
                return (line.text, lines[i + 1].text)
            }
        }
        return nil
    }

    /// Nothing was said before the first clip: no caption may come from
    /// silence (build 10: a session started from the bar sends no finalize
    /// over its first, silent audio — that used to produce “我。”).
    private func noPhantomRows(_ sample: CaptionSample) {
        let phantoms = sample.lines.filter { $0.text.trimmingCharacters(in: .whitespaces).hasPrefix("我。") }
        XCTAssertTrue(phantoms.isEmpty, "caption lines from silence: \(phantoms.map(\.text))")
        noCaptionBeforeFirstClip()
    }

    /// No final speech from the server before the first clip starts.
    private func noCaptionBeforeFirstClip() {
        guard let onset = events("clip.onset").first?["t"] as? Double else { return XCTFail("no clip onset logged") }
        let early = events("tokens").filter { ($0["t"] as? Double ?? 0) < onset && !(($0["fs"] as? String) ?? "").isEmpty }
        XCTAssertTrue(early.isEmpty, "caption text before anyone spoke: \(early.compactMap { $0["fs"] })")
    }

    func testHoldSpeakRelease() throws {
        launchFaceToFace(their: "es", cues: [
            Cue(on: "bar.down", n: 1, delay: 0.4, clip: "me_zh_station"),
            Cue(on: "bar.down", n: 2, delay: 0.4, clip: "me_zh_price"),
            Cue(on: "speech.end", n: 1, delay: 1.0, clip: "es_reply_station"),
        ])
        expectVisible("emptyState.faceToFace", timeout: 3)
        snap("empty")

        // 1. Hold (not listening yet: the hold starts the session) → release → spoken.
        let t0 = hold("me_zh_station")
        waitForEvent("speech.first_sound", after: t0, timeout: 15)
        snap("speaking")
        waitForEvent("speech.end", after: t0, timeout: 20)
        let mine = captions()
        let myRow = row(big: Script.isLatin, small: Script.hasCJK, in: mine)
        XCTAssertNotNil(myRow, "my row should show the Spanish translation big, my Chinese small: \(mine.lines.map(\.text))")
        snap("my-row")

        // 2. Their reply (starts 1 s after the phone finished): captioned, Chinese big.
        let reply = clipEvent("clip.end", "es_reply_station", after: t0, timeout: 20)
        wait(untilMs: (reply?["t"] as? Double ?? Self.nowMs()) + 4000)
        let theirs = captions()
        XCTAssertNotNil(row(big: Script.hasCJK, small: Script.isLatin, in: theirs),
                        "their reply should show the Chinese translation big, the Spanish small: \(theirs.lines.map(\.text))")
        XCTAssertTrue(events("speech.requested", after: t0).count == 1, "their reply must not be read aloud")
        snap("their-reply")

        // 3. A second sentence.
        let t1 = hold("me_zh_price")
        waitForEvent("speech.first_sound", after: t1, timeout: 15)
        waitForEvent("speech.end", after: t1, timeout: 20)
        Thread.sleep(forTimeInterval: 0.5)
        snap("two-sentences")

        // 4. Speaker buttons: play toggles to stop; another row switches.
        let speakers = rowSpeakerButtons
        XCTAssertEqual(speakers.count, 2, "one speaker button per own sentence")
        let t2 = Self.nowMs()
        speakers.element(boundBy: 1).tap() // the older sentence (newest is on top)
        waitForEvent("speech.start", after: t2, timeout: 5)
        XCTAssertEqual(rowButtonsPlaying(), 1, "the playing row shows Stop")
        snap("replay-older")
        let t3 = Self.nowMs()
        rowSpeakerButtons.element(boundBy: 0).tap() // the newer one: switches
        let requested = waitForEvent("speech.requested", after: t3, timeout: 5)
        XCTAssertEqual(rowButtonsPlaying(), 1, "only one sentence plays at a time")
        XCTAssertEqual(requested?["cached"] as? Bool, true, "a replay should come from the cache")
        // Stop it with its own button.
        app.buttons.matching(NSPredicate(format: "identifier != 'stop' AND label == %@", L("Stop"))).firstMatch.tap()
        waitForEvent("speech.end", after: t3, timeout: 5)
        XCTAssertEqual(rowButtonsPlaying(), 0, "Stop on the row stops the voice")
        snap("replay-stopped")

        // 5. Double-tap a sentence → full screen; a tap closes it.
        let mySentence = app.descendants(matching: .any).matching(identifier: "caption.big")
            .matching(NSPredicate(format: "label MATCHES %@", ".*[A-Za-z]{3}.*")).firstMatch
        XCTAssertTrue(mySentence.exists, "my sentence on screen")
        mySentence.doubleTap()
        let full = expectVisible("fullscreen", timeout: 4, "full-screen sentence")
        snap("full-screen")
        full.tap()
        XCTAssertTrue(waitGone(full, timeout: 4), "a tap closes full screen")
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
        snap("stopped")

        // 6. Stopped: a sentence can still be replayed, to its end, without
        // listening again; the audio session is given back afterwards. Then
        // the bar starts a new session as if nothing had happened.
        let t4 = Self.nowMs()
        rowSpeakerButtons.element(boundBy: 0).tap()
        waitForEvent("speech.first_sound", after: t4, timeout: 5)
        let ended = waitForEvent("speech.end", after: t4, timeout: 20)
        XCTAssertTrue(events("captions.start_requested", after: t4).isEmpty, "a replay doesn't start listening")
        let released = waitForEvent("session.released", after: ended?["t"] as? Double ?? t4, timeout: 5)
        XCTAssertNil(released?["error"], "the audio session is given back after a replay")
        let t5 = Self.nowMs()
        element("talkbar").tap()
        waitForEvent("ws.open", after: t5, timeout: 15)
        element("stop").tap()
        waitForEvent("captions.stopped", after: t5, timeout: 10)
    }

    /// The very first press, at the bar's right end: the Stop button appears
    /// next to the bar while the finger is down and makes the bar narrower.
    /// The finger didn't move: it still counts as a release on the bar.
    func testFirstPressAtTheBarsEdgeCounts() throws {
        launchFaceToFace(their: "es", cues: [Cue(on: "bar.down", n: 1, delay: 0.4, clip: "me_zh_station")])
        let t0 = Self.nowMs()
        element("talkbar").coordinate(withNormalizedOffset: CGVector(dx: 0.97, dy: 0.5))
            .press(forDuration: Clip.named("me_zh_station").holdSeconds())
        let release = waitForEvent("f2f.release", after: t0, timeout: 10)
        XCTAssertEqual(release?["inside"] as? Bool, true, "released where it was pressed")
        waitForEvent("speech.first_sound", after: t0, timeout: 15)
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
    }

    func testTapListensAndTheirReplyAndSlideOff() throws {
        launchFaceToFace(their: "auto", cues: [
            Cue(on: "audio.start", delay: 2.0, clip: "es_reply_station"),
            Cue(on: "bar.down", n: 2, delay: 0.4, clip: "me_zh_thanks"),
        ])
        // A tap only starts listening.
        let t0 = Self.nowMs()
        element("talkbar").tap()
        waitForEvent("ws.open", after: t0, timeout: 15)
        XCTAssertTrue(element("stop").waitForExistence(timeout: 3), "listening after a tap")
        snap("listening")

        // Their Spanish: captioned (Chinese big), language found → "Auto · Spanish".
        let end = clipEvent("clip.end", "es_reply_station", timeout: 20)
        wait(untilMs: (end?["t"] as? Double ?? Self.nowMs()) + 4000)
        let sample = captions()
        attach([sample], name: "their-reply-lines")
        noPhantomRows(sample)
        let bar = element("languages")
        let expected = L("Auto · %@", languageName("es"))
        // Build 10: Auto locks on a complete sentence (and switches after two
        // sentences in another language), so Spanish locks as Spanish.
        XCTAssertEqual(events("f2f.their_language").first?["lang"] as? String, "es", "their language detected")
        XCTAssertTrue(events("f2f.their_language_switch").isEmpty, "no wrong lock to switch away from")
        XCTAssertTrue(((bar.value as? String) ?? "").contains(expected), "language bar shows \(expected): \(bar.value ?? "nil")")
        XCTAssertNotNil(row(big: Script.hasCJK, small: Script.isLatin, in: sample),
                        "their reply: Chinese big, Spanish small: \(sample.lines.map(\.text))")
        XCTAssertTrue(events("speech.requested").isEmpty, "a tap and their speech must not be read aloud")
        snap("their-reply-auto-spanish")

        // The language sheet in face to face.
        bar.tap()
        XCTAssertTrue(app.navigationBars[L("Languages")].waitForExistence(timeout: 4), "language sheet title")
        XCTAssertTrue(app.staticTexts[L("Their language").uppercased()].exists || app.staticTexts[L("Their language")].exists, "“Their language” section")
        XCTAssertTrue(app.staticTexts[L("In Face to Face, what you say is also translated into their language and read aloud.")].exists,
                      "face-to-face footnote")
        snap("language-sheet-face-to-face")
        app.navigationBars.buttons[L("Done")].tap()

        // Slide off the bar while holding: cancelled, nothing spoken.
        let t1 = Self.nowMs()
        element("talkbar").press(forDuration: Clip.named("me_zh_thanks").holdSeconds() - 0.5, thenDragTo: element("modePicker"))
        snap("slide-off")
        waitForEvent("f2f.release", after: t1, timeout: 3)
        Thread.sleep(forTimeInterval: 3)
        XCTAssertTrue(events("speech.requested", after: t1).isEmpty, "slide-off must not speak")
        XCTAssertEqual(events("f2f.release", after: t1).first?["inside"] as? Bool, false, "released outside the bar")
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
    }

    func testAutoAsksWhichLanguage() throws {
        launchFaceToFace(their: "auto", cues: [Cue(on: "bar.down", n: 1, delay: 0.4, clip: "me_zh_station")])
        let t0 = hold("me_zh_station")
        waitForEvent("f2f.ask_language", after: t0, timeout: 15)
        XCTAssertTrue(element("quickPicker").waitForExistence(timeout: 4) || app.navigationBars[L("Their language")].exists,
                      "the quick language picker")
        XCTAssertTrue(app.staticTexts[L("Say this in…").uppercased()].exists || app.staticTexts[L("Say this in…")].exists,
                      "“Say this in…”")
        snap("quick-picker")
        // Every row names a language (none blank, none pre-ticked: nothing is picked yet).
        let picker = element("quickPicker")
        let ticked = picker.images.matching(identifier: "checkmark").count
        XCTAssertEqual(ticked, 0, "a row is ticked before anything was picked")
        let blank = picker.buttons.allElementsBoundByIndex.filter { $0.label.trimmingCharacters(in: .whitespaces).isEmpty }
        XCTAssertTrue(blank.isEmpty, "blank rows in the quick picker: \(blank.count)")
        noCaptionBeforeFirstClip()
        // Spanish: in the short list, or under "More Languages…" (search).
        var spanish = picker.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", languageName("es"))).firstMatch
        if !spanish.exists {
            picker.buttons[L("More Languages…")].tap()
            let search = app.searchFields.firstMatch
            XCTAssertTrue(search.waitForExistence(timeout: 3), "language search")
            search.tap()
            search.typeText("Español")
            spanish = app.buttons.matching(NSPredicate(format: "label CONTAINS %@", "Español")).firstMatch
        }
        XCTAssertTrue(spanish.waitForExistence(timeout: 3), "Spanish in the quick picker")
        let t1 = Self.nowMs()
        spanish.tap()
        waitForEvent("speech.first_sound", after: t1, timeout: 15)
        snap("spoken-after-pick")
        waitForEvent("speech.end", after: t1, timeout: 20)
        let sample = captions()
        XCTAssertNotNil(row(big: Script.isLatin, small: Script.hasCJK, in: sample), "my row after the pick: \(sample.lines.map(\.text))")
        // "火车" rather than "火车站": the re-sent words sometimes come back as
        // "火车上" (recognition, not the app); what matters is one row.
        let rowsWithMyWords = sample.small.filter { $0.contains("火车") }.count + sample.big.filter { $0.contains("火车") }.count
        XCTAssertEqual(rowsWithMyWords, 1, "my sentence should appear once: \(sample.lines.map(\.text))")
        XCTAssertTrue(((element("languages").value as? String) ?? "").hasPrefix(languageName("es")), "picked language shown")
        noPhantomRows(sample)
        snap("after-pick")
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
    }

    func testFullScreenTipAtMostThreeTimes() throws {
        // Shown twice before: this session shows it the third and last time.
        // The speech starts a fixed 0.2 s after the microphone, not 0.4 s
        // after the touch: Soniox's reading of "非常感谢" depends on how much
        // audio comes before it (0 % or 36–57 % CER as the simulator's mic
        // start moved 0.1–0.4 s, both in build 9 and 10), and the recognition
        // check needs the same audio every run. Cold holds that start on the
        // touch (and measure what's lost before the mic) are in testHoldSpeakRelease.
        let thanks = Cue(on: "audio.start", n: 0, delay: 0.2, clip: "me_zh_thanks")
        launchFaceToFace(their: "es", cues: [thanks],
                         seed: ["fullScreenTipDisplays": 2])
        var t = hold("me_zh_thanks")
        waitForEvent("speech.end", after: t, timeout: 25)
        XCTAssertTrue(element("fullscreenTip").waitForExistence(timeout: 4), "the full-screen tip (3rd time)")
        snap("tip-third-time")
        waitForEvent("ui.tip", timeout: 2) { $0["displays"] as? Int == 3 }
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
        app.terminate()

        launch(reset: false, cues: [thanks])
        expectVisible("talkbar", timeout: 15)
        t = hold("me_zh_thanks")
        waitForEvent("speech.end", after: t, timeout: 25)
        Thread.sleep(forTimeInterval: 2.5)
        XCTAssertFalse(element("fullscreenTip").exists, "the tip came back a 4th time")
        snap("no-tip-fourth-time")
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
    }
}
