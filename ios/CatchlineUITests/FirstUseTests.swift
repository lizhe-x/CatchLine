import XCTest

/// A brand-new install: language onboarding → the one-time "What do you want
/// to do?" card → a mode → that mode's empty state → the real microphone
/// prompt on the first touch of the talk bar. Relaunch: the card stays away.
final class FirstUseTests: SelfTestCase {
    func testFirstUse() throws {
        app = XCUIApplication()
        app.resetAuthorizationStatus(for: .microphone) // the real prompt, once
        launch(reset: true, seed: nil)

        let cont = expectVisible("onboarding.continue", timeout: 15, "language onboarding")
        snap("onboarding")
        XCTAssertTrue(app.staticTexts[L("Choose Your Languages")].exists, "onboarding title")
        cont.tap()

        let chooser = expectVisible("chooser.faceToFace", timeout: 10, "mode chooser card")
        XCTAssertTrue(app.staticTexts[L("What do you want to do?")].exists, "chooser title")
        XCTAssertTrue(element("chooser.captions").exists, "chooser offers Captions")
        snap("mode-chooser")
        chooser.tap()

        expectVisible("emptyState.faceToFace", timeout: 5, "face-to-face empty state")
        XCTAssertTrue(app.staticTexts[L("Talk with someone in front of you")].exists, "face-to-face purpose")
        snap("face-to-face-empty")

        // First touch of the bar: the system microphone prompt; allowing starts listening.
        let bar = expectVisible("talkbar")
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        bar.press(forDuration: 0.8)
        let alert = springboard.alerts.firstMatch
        XCTAssertTrue(alert.waitForExistence(timeout: 10), "microphone permission prompt")
        snap("microphone-prompt")
        let allow = alert.buttons.matching(NSPredicate(format: "label IN %@", ["Allow", "允许", "好", "OK"])).firstMatch
        (allow.exists ? allow : alert.buttons.element(boundBy: alert.buttons.count - 1)).tap()

        waitForEvent("ws.open", timeout: 20)
        XCTAssertTrue(element("stop").waitForExistence(timeout: 5), "listening after allowing the microphone")
        XCTAssertTrue(events("speech.requested").isEmpty, "nothing is spoken for the touch that asked for the microphone")
        snap("listening")
        stopListeningIfNeeded()
        app.terminate()

        // Relaunch: no card again, the mode is remembered.
        launch(reset: false)
        expectVisible("emptyState.faceToFace", timeout: 10, "face to face remembered")
        Thread.sleep(forTimeInterval: 2.5) // the card would come after ~0.6 s
        XCTAssertFalse(element("chooser.faceToFace").exists, "the mode chooser came back on relaunch")
        XCTAssertFalse(element("onboarding.continue").exists, "onboarding came back on relaunch")
        snap("relaunch")
    }
}
