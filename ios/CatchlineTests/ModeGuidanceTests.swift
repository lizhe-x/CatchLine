import Foundation
import Testing
@testable import Catchline

// 2026-12-07 (build 8): the one-time "what do you want to do?" card, empty
// states that say what each mode is for, no face-to-face hint card, the tip
// mentions double-tap, and switching modes stops listening.

private func waitFor(_ condition: @MainActor () -> Bool) async {
    for _ in 0..<200 where !condition() { try? await Task.sleep(for: .milliseconds(10)) }
}

@MainActor
struct ModeChooserTests {
    private let ready = ModeChooserRule.Moment(onboarded: true, alreadyShown: false, listening: false, paywall: false,
                                               consentAlert: false, otherSheet: false, tipVisible: false)

    @Test func freshInstallSeesItRightAfterTheLanguageOnboarding() {
        var m = ready
        m.onboarded = false
        #expect(!ModeChooserRule.shouldShow(m)) // not over the first-launch screen
        m.onboarded = true
        #expect(ModeChooserRule.shouldShow(m))
    }

    /// Upgrading from 1.0.1 / build 6–7: onboarded long ago, but the flag is
    /// new, so the card shows once on the first launch of this version.
    @Test func upgradingUserSeesItOnce() {
        let defaults = UserDefaults(suiteName: "upgrade-\(UUID().uuidString)")!
        defaults.set(true, forKey: Prefs.onboarded)
        defaults.set(CaptionMode.captions.rawValue, forKey: Prefs.captionMode)
        var m = ready
        m.onboarded = defaults.bool(forKey: Prefs.onboarded)
        m.alreadyShown = defaults.bool(forKey: Prefs.modeChooserShown)
        #expect(ModeChooserRule.shouldShow(m))
        defaults.set(true, forKey: Prefs.modeChooserShown) // the screen sets it as it shows the card
        m.alreadyShown = defaults.bool(forKey: Prefs.modeChooserShown)
        #expect(!ModeChooserRule.shouldShow(m)) // never again
    }

    @Test func neverAtTheWrongMoment() {
        var cases: [ModeChooserRule.Moment] = []
        var m = ready; m.listening = true; cases.append(m)
        m = ready; m.paywall = true; cases.append(m)
        m = ready; m.consentAlert = true; cases.append(m)
        m = ready; m.otherSheet = true; cases.append(m)
        m = ready; m.tipVisible = true; cases.append(m) // never with the full-screen tip
        m = ready; m.alreadyShown = true; cases.append(m)
        #expect(cases.map(ModeChooserRule.shouldShow) == [false, false, false, false, false, false])
    }

    /// Each row names its mode as the switch at the top does.
    @Test func rowsSayWhatEachModeIsFor() {
        let captions = ModeIntro.of(.captions)
        #expect(captions.mode == .captions)
        #expect(captions.name == String(localized: "Captions"))
        #expect(captions.title == "Listen to others")
        #expect(captions.body == "Meetings, classes, videos, calls. Shows captions and translation only; the phone stays silent.")
        let face = ModeIntro.of(.faceToFace)
        #expect(face.mode == .faceToFace)
        #expect(face.name == String(localized: "Face to Face"))
        #expect(face.title == "Talk with someone in front of you")
        #expect(face.body == "You each speak your own language. Hold to speak, and the phone reads it aloud to them.")
    }

    /// The tip waits while the chooser card is up.
    @Test func fullScreenTipNeverWithTheChooser() {
        var rule = FullScreenTipRule(displays: 0, finished: false)
        let shown = rule.sentenceFinished(.init(faceToFace: true, holding: false, playing: false, chooserVisible: true, ownSentence: true))
        #expect(!shown)
    }
}

@MainActor
struct EmptyStateTests {
    @Test func eachModeSaysWhatItIsForAndHowToStart() {
        #expect(ModeIntro.howToStart(.captions, listening: false) == "Tap Start to begin listening.")
        #expect(ModeIntro.howToStart(.captions, listening: true) == "Listening… start talking")
        #expect(ModeIntro.howToStart(.faceToFace, listening: false) == "Hold the bar below and speak, or tap it to start listening.")
        #expect(ModeIntro.howToStart(.faceToFace, listening: true) == "Hold the bar while you speak to have it read aloud. Their replies appear here.")
        #expect(ModeIntro.of(.captions).icon != ModeIntro.of(.faceToFace).icon)
    }
}

@MainActor
struct RetiredStringsTests {
    private static let languages = ["ar", "de", "es", "fr", "hi", "id", "it", "ja", "ko", "pt-BR", "ru", "tr", "vi", "zh-Hans", "zh-Hant"]

    private func bundle(_ language: String) throws -> Bundle {
        let path = try #require(Bundle(for: Captioner.self).path(forResource: language, ofType: "lproj"))
        return try #require(Bundle(path: path))
    }

    @Test func hintCardAndOldTipTextAreGone() throws {
        for language in Self.languages {
            let b = try bundle(language)
            for key in ["They just talk — their words appear here in your language.", "Got It",
                        "Hold the bar below while you speak; when you let go, it’s read aloud in their language. To just listen, tap it.",
                        "Tap here to show this sentence full screen.", "Captions will appear here"] {
                #expect(b.localizedString(forKey: key, value: "∅", table: nil) == "∅", "\(language) still has \(key)")
            }
        }
    }

    @Test func newStringsInEveryLanguage() throws {
        let keys = ["Listen to others", "Meetings, classes, videos, calls. Shows captions and translation only; the phone stays silent.",
                    "Talk with someone in front of you", "You each speak your own language. Hold to speak, and the phone reads it aloud to them.",
                    "Tap Start to begin listening.", "What do you want to do?",
                    "Tap here to show this sentence full screen. You can also double-tap the sentence."]
        for language in Self.languages {
            let b = try bundle(language)
            for key in keys {
                #expect(b.localizedString(forKey: key, value: "∅", table: nil) != "∅", "\(language) is missing \(key)")
            }
        }
        let zh = try bundle("zh-Hans")
        #expect(zh.localizedString(forKey: "Tap here to show this sentence full screen. You can also double-tap the sentence.", value: nil, table: nil)
            == "点这里把这句话全屏放大，给对方看。双击这句话也可以。")
        #expect(zh.localizedString(forKey: "Listen to others", value: nil, table: nil) == "听别人说")
        #expect(zh.localizedString(forKey: "Talk with someone in front of you", value: nil, table: nil) == "和面前的人对话")
    }
}

@MainActor
struct SwitchingModesStopsListeningTests {
    private func running(their: String = "es") -> ColdStartRig {
        let rig = ColdStartRig(their: their)
        rig.captioner.startForTesting(config: CaptionSettings(sourceLang: their, targetLang: "zh", terms: "", background: "").faceToFaceConfig(theirs: their))
        rig.captioner.transcript.apply([SonioxToken(text: "Hola", isFinal: true, translationStatus: "original", language: "es"),
                                        SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)])
        return rig
    }

    @Test func faceToFaceToCaptionsStopsAndDoesntRestart() async {
        let rig = running()
        #expect(rig.captioner.isRunning)
        await rig.f2f.switchMode(to: .captions)
        #expect(!rig.captioner.isRunning) // stopped like the Stop button
        try? await Task.sleep(for: .milliseconds(100))
        #expect(!rig.captioner.isRunning) // nothing restarts
        #expect(rig.starts.isEmpty)
        #expect(rig.captioner.transcript.rows.map(\.source) == ["Hola"]) // captions stay
    }

    @Test func captionsToFaceToFaceStopsToo() async {
        let rig = running()
        await rig.f2f.switchMode(to: .faceToFace)
        #expect(!rig.captioner.isRunning)
        #expect(rig.starts.isEmpty)
        #expect(rig.captioner.transcript.rows.count == 1)
    }

    @Test func switchingWhileHoldingLeavesNothingStuck() async {
        let rig = running()
        rig.f2f.press()
        #expect(rig.f2f.talk == .holding)
        await rig.f2f.switchMode(to: .captions)
        #expect(rig.f2f.talk == .idle)
        rig.f2f.release(inside: true) // the finger lifting later changes nothing
        #expect(rig.engine.calls.isEmpty)
        #expect(!rig.captioner.isRunning)
        // The bar works again: a new press starts a fresh session.
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning }
        #expect(rig.captioner.isRunning)
    }

    @Test func switchingWhilePreparingOrSpeakingStopsTheVoice() async {
        let rig = running()
        rig.engine.hangs = ["es"] // stays in "Preparing…"
        rig.f2f.press()
        let open = rig.captioner.lastMarkerForTesting
        rig.send(.marker(open))
        rig.send(.tokens([SonioxToken(text: "你好", isFinal: true, translationStatus: "original", language: "zh"),
                          SonioxToken(text: "Hola", isFinal: true, translationStatus: "translation", language: "es", sourceLanguage: "zh")]))
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: true)
        rig.send(.marker(rig.captioner.lastMarkerForTesting))
        #expect(rig.f2f.talk == .preparing)
        #expect(rig.f2f.playingID != nil)
        await rig.f2f.switchMode(to: .captions)
        #expect(rig.f2f.talk == .idle)
        #expect(rig.f2f.playingID == nil)
        #expect(!rig.captioner.isRunning)
        await waitFor { !rig.captioner.micMuted }
        #expect(!rig.captioner.micMuted)
    }

    /// A hold was still opening the session when the mode changed: the
    /// session that comes up is closed again.
    @Test func switchingWhileAHoldIsStartingTheSession() async {
        let rig = ColdStartRig()
        rig.startDelay = .milliseconds(300)
        rig.f2f.press()
        try? await Task.sleep(for: .milliseconds(50))
        await rig.f2f.switchMode(to: .captions)
        await waitFor { !rig.starts.isEmpty }
        try? await Task.sleep(for: .milliseconds(450))
        #expect(!rig.captioner.isRunning)
        #expect(rig.f2f.talk == .idle)
        #expect(rig.engine.calls.isEmpty)
    }
}
