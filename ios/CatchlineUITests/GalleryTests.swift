import XCTest

/// --full only: the main screens on other devices / languages / appearance /
/// text sizes, for screenshots (light checks only). run.sh sets
/// SELFTEST_GALLERY=1 and picks the device, language and settings.
final class GalleryTests: SelfTestCase {
    override func setUpWithError() throws {
        try super.setUpWithError()
        try XCTSkipUnless(SelfTestEnv.gallery, "gallery runs with run.sh --full")
    }

    func testScreens() throws {
        // First launch.
        launch(reset: true, seed: nil)
        expectVisible("onboarding.continue", timeout: 15).tap()
        expectVisible("chooser.captions", timeout: 10)
        snap("mode-chooser")
        element("chooser.captions").tap()
        expectVisible("emptyState.captions", timeout: 5)
        snap("captions-empty")
        app.terminate()

        // Captions with speech.
        launch(cues: [Cue(on: "audio.start", delay: 1.0, clip: "es_talk")])
        expectVisible("start", timeout: 15).tap()
        let end = clipEvent("clip.end", "es_talk", timeout: 25)
        wait(untilMs: (end?["t"] as? Double ?? Self.nowMs()) + 3000)
        XCTAssertFalse(captions().big.isEmpty, "captions on screen")
        snap("captions-spanish")
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
        element("languages").tap()
        _ = app.navigationBars[L("Languages")].waitForExistence(timeout: 4)
        snap("language-sheet")
        app.navigationBars.buttons[L("Done")].tap()
        element("settings").tap()
        Thread.sleep(forTimeInterval: 1)
        snap("settings")
        app.terminate()

        // Face to face: one sentence.
        launch(seed: Self.baseSeed.merging(["captionMode": "faceToFace", "sourceLang": "es"]) { $1 },
               cues: [Cue(on: "bar.down", n: 1, delay: 0.4, clip: "me_zh_station")])
        expectVisible("emptyState.faceToFace", timeout: 15)
        snap("face-to-face-empty")
        element("talkbar").press(forDuration: Clip.named("me_zh_station").holdSeconds())
        waitForEvent("speech.end", timeout: 25)
        Thread.sleep(forTimeInterval: 0.5)
        snap("face-to-face-sentence")
        app.descendants(matching: .any).matching(identifier: "caption.big").firstMatch.doubleTap()
        if element("fullscreen").waitForExistence(timeout: 4) {
            snap("full-screen")
            element("fullscreen").tap()
        }
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
        app.terminate()

        // Paywall.
        launch(extra: ["-CatchlineShowPaywall", "YES"])
        expectVisible("paywall", timeout: 15)
        Thread.sleep(forTimeInterval: 1.5)
        snap("paywall")
    }
}
