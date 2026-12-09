import XCTest

/// Screenshots for catchlineapp.com (tools/website-shots/run.sh), not a check:
/// a meeting in Captions, asking the way in Face to Face, the full-screen
/// sentence and the settings. Recognition and translation are real; only the
/// microphone is scripted. Skipped unless SELFTEST_WEBSITE=1.
final class WebsiteShotsTests: SelfTestCase {
    override func setUpWithError() throws {
        try super.setUpWithError()
        try XCTSkipUnless(SelfTestEnv.env["SELFTEST_WEBSITE"] == "1",
                          "website screenshots run with tools/website-shots/run.sh")
    }

    /// My language: the UI language.
    private var mine: String { String(SelfTestEnv.language.prefix(2)) }
    /// Theirs: English, or Spanish for the English pages.
    private var theirs: String { mine == "en" ? "es" : "en" }

    private var seed: [String: Any] {
        Self.baseSeed.merging(["targetLang": mine, "sourceLang": theirs]) { $1 }
    }

    func testCaptions() throws {
        let clips = (1...5).map { "web_meet_\(theirs)_\($0)" }
        var delay = 0.8
        var cues: [Cue] = []
        for name in clips {
            cues.append(Cue(on: "audio.start", delay: delay, clip: name))
            delay += Clip.named(name).durationMs / 1000 + 1.6
        }
        launch(seed: seed, cues: cues)
        expectVisible("start", timeout: 15).tap()
        let end = clipEvent("clip.end", clips[4], timeout: 45)
        wait(untilMs: (end?["t"] as? Double ?? Self.nowMs()) + 4000)
        XCTAssertGreaterThanOrEqual(captions().big.count, 5)
        snap("captions")
    }

    func testFaceToFace() throws {
        launch(seed: seed.merging(["captionMode": "faceToFace"]) { $1 }, cues: [
            Cue(on: "bar.down", n: 1, delay: 0.4, clip: "web_me_\(mine)_1"),
            Cue(on: "speech.end", n: 1, delay: 1.0, clip: "web_reply_\(theirs)"),
            Cue(on: "bar.down", n: 2, delay: 0.4, clip: "web_me_\(mine)_2"),
            // Late: first the full screen of my second sentence.
            Cue(on: "speech.end", n: 2, delay: 9, clip: "web_reply_\(theirs)_2"),
        ])
        expectVisible("talkbar", timeout: 15)
        let t0 = Self.nowMs()
        element("talkbar").press(forDuration: Clip.named("web_me_\(mine)_1").holdSeconds())
        waitForEvent("speech.end", after: t0, timeout: 30)
        let reply = clipEvent("clip.end", "web_reply_\(theirs)", after: t0, timeout: 25)
        wait(untilMs: (reply?["t"] as? Double ?? Self.nowMs()) + 4000)
        let t1 = Self.nowMs()
        element("talkbar").press(forDuration: Clip.named("web_me_\(mine)_2").holdSeconds())
        waitForEvent("speech.end", after: t1, timeout: 30)
        // The first-use tip points at the full-screen button; close it.
        Thread.sleep(forTimeInterval: 1.5)
        snap("face-to-face-tip")
        let newest = app.descendants(matching: .any).matching(identifier: "caption.big").firstMatch
        newest.doubleTap()
        expectVisible("fullscreen", timeout: 5)
        Thread.sleep(forTimeInterval: 1)
        snap("full-screen")
        element("fullscreen").tap()
        // Opening full screen retires the tip for good.
        let answer = clipEvent("clip.end", "web_reply_\(theirs)_2", after: t1, timeout: 25)
        wait(untilMs: (answer?["t"] as? Double ?? Self.nowMs()) + 4000)
        XCTAssertGreaterThanOrEqual(captions().big.count, 4)
        snap("face-to-face")
    }

    func testSettings() throws {
        let words = ["zh": "陈美玲, Maria Lopez, 首页改版, 上线日期",
                     "es": "Maria Lopez, Mei Chen, página de inicio, lanzamiento",
                     "en": "Maria Lopez, Mei Chen, home page, launch date"]
        let notes = ["zh": "新首页上线前的团队会议。",
                     "es": "Reunión del equipo antes del lanzamiento de la nueva página.",
                     "en": "Team meeting before the new home page goes live."]
        // The second mock: the free plan (the others show the Pro one).
        launch(seed: seed.merging(["terms": words[mine]!, "background": notes[mine]!]) { $1 }, mock: SelfTestEnv.mockEmpty)
        expectVisible("settings", timeout: 15).tap()
        Thread.sleep(forTimeInterval: 2)
        snap("settings")
    }

    /// The list of languages (App Store screenshots only).
    func testLanguages() throws {
        launch(seed: seed)
        expectVisible("settings", timeout: 15).tap()
        Thread.sleep(forTimeInterval: 1.5)
        app.cells.element(boundBy: 1).tap()
        XCTAssertTrue(app.searchFields.firstMatch.waitForExistence(timeout: 5))
        Thread.sleep(forTimeInterval: 1.5)
        snap("languages")
    }
}
