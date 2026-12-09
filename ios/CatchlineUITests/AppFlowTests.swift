import XCTest

/// Switching modes, the language sheet, the China storefront consent and the
/// paywall when the quota has run out.
final class AppFlowTests: SelfTestCase {
    /// Switching Captions → Face to Face while listening stops listening,
    /// doesn't start again by itself, and keeps the captions.
    func testSwitchingModesStopsListening() throws {
        launch(cues: [Cue(on: "audio.start", delay: 1.0, clip: "es_talk")])
        expectVisible("start", timeout: 15).tap()
        let onset = clipEvent("clip.onset", "es_talk", timeout: 15)
        wait(untilMs: (onset?["t"] as? Double ?? Self.nowMs()) + 6000)
        let before = captions()
        XCTAssertFalse(before.lines.isEmpty, "captions while listening")
        snap("captions-listening")

        let t = Self.nowMs()
        modeSegment("Face to Face").tap()
        waitForEvent("mode.switch_done", after: t, timeout: 10)
        waitForEvent("captions.stopped", after: t, timeout: 10)
        XCTAssertFalse(element("stop").exists, "still listening after switching modes")
        XCTAssertEqual(element("status").label, L("Ready"), "status after switching")
        Thread.sleep(forTimeInterval: 2)
        XCTAssertTrue(events("ws.open", after: t).isEmpty, "face to face started listening by itself")
        XCTAssertFalse(captions().lines.isEmpty, "the captions should stay after switching")
        snap("switched-to-face-to-face")

        modeSegment("Captions").tap()
        Thread.sleep(forTimeInterval: 1)
        XCTAssertTrue(element("start").exists || app.buttons[L("New Session")].exists, "back in captions, not listening")
        snap("back-to-captions")
    }

    /// Stop while it still says “Connecting…”: up to 2.0.1 the app then came
    /// up as “Live” with the microphone off and a Stop button that did nothing.
    func testStopWhileConnecting() throws {
        launch(extra: ["-CatchlineSlowConnect", "2"])
        for (mode, starter) in [("captions", "start"), ("face to face", "talkbar")] {
            if starter == "talkbar" { modeSegment("Face to Face").tap() }
            let t0 = Self.nowMs()
            expectVisible(starter, timeout: 10).tap()
            expectVisible("stop", timeout: 3, "Stop is there while connecting (\(mode))")
            XCTAssertEqual(element("status").label, L("Connecting…"), mode)
            element("stop").tap()
            waitForEvent("captions.stopped", after: t0, timeout: 5)
            snap("stopped-while-connecting")
            Thread.sleep(forTimeInterval: 2.5) // the connection would be there by now
            XCTAssertEqual(element("status").label, L("Ready"), "it stays stopped (\(mode))")
            XCTAssertFalse(element("stop").exists, "no Stop button left (\(mode))")
        }
        // And it still works.
        let t1 = Self.nowMs()
        element("talkbar").tap()
        waitForEvent("status", after: t1, timeout: 15) { $0["value"] as? String == "live" }
        element("stop").tap()
        waitForEvent("captions.stopped", after: t1, timeout: 8)
    }

    /// The shared language sheet, in caption mode.
    func testLanguageSheetCaptions() throws {
        launch(seed: Self.baseSeed.merging(["sourceLang": "es"]) { $1 })
        let bar = expectVisible("languages", timeout: 15)
        XCTAssertTrue(((bar.value as? String) ?? "").hasPrefix(languageName("es")), "caption mode shows their language first: \(bar.value ?? "")")
        bar.tap()
        XCTAssertTrue(app.navigationBars[L("Languages")].waitForExistence(timeout: 4), "sheet title")
        for header in ["Their language", "Your language"] {
            XCTAssertTrue(app.staticTexts[L(header).uppercased()].exists || app.staticTexts[L(header)].exists, "section \(header)")
        }
        snap("language-sheet-captions")
        app.navigationBars.buttons[L("Done")].tap()
    }

    /// China mainland storefront: the consent alert comes before anything
    /// is sent, in both modes.
    func testChinaConsentBeforeAnythingIsSent() throws {
        launch(extra: ["-CatchlineStorefront", "CHN"])
        expectVisible("start", timeout: 15).tap()
        let alert = app.alerts[L("Audio Is Processed in the United States")]
        XCTAssertTrue(alert.waitForExistence(timeout: 5), "consent alert (captions)")
        snap("consent-captions")
        alert.buttons[L("Not Now")].tap()

        modeSegment("Face to Face").tap()
        element("talkbar").press(forDuration: 1.0)
        XCTAssertTrue(alert.waitForExistence(timeout: 5), "consent alert (face to face, after the touch)")
        snap("consent-face-to-face")
        alert.buttons[L("Not Now")].tap()

        Thread.sleep(forTimeInterval: 1)
        for e in ["captions.start_requested", "lease.ok", "ws.open", "audio.first_sent"] {
            XCTAssertTrue(events(e).isEmpty, "\(e) happened without consent")
        }
    }

    /// Out of free time: the paywall comes up instead of captions.
    func testQuotaRunOutShowsPaywall() throws {
        launch(mock: SelfTestEnv.mockEmpty)
        expectVisible("start", timeout: 15).tap()
        waitForEvent("quota.exhausted", timeout: 10)
        XCTAssertTrue(element("paywall").waitForExistence(timeout: 5), "paywall after the quota ran out")
        XCTAssertTrue(events("ws.open").isEmpty, "a stream opened without quota")
        snap("paywall")
    }
}
