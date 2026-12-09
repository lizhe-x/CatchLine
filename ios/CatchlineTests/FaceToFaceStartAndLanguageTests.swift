import Foundation
import Testing
@testable import Catchline

// 2026-12-07 (build 7): no separate Start in face to face — the talk bar
// starts listening itself — and one language model for both modes.

private func spoken(_ text: String, _ language: String) -> SonioxToken {
    SonioxToken(text: text, isFinal: true, translationStatus: "original", language: language)
}

private func translated(_ text: String, into language: String, from source: String) -> SonioxToken {
    SonioxToken(text: text, isFinal: true, translationStatus: "translation", language: language, sourceLanguage: source)
}

private func waitFor(_ condition: @MainActor () -> Bool) async {
    for _ in 0..<200 where !condition() { try? await Task.sleep(for: .milliseconds(10)) }
}

@MainActor
final class ColdStartRig {
    let defaults: UserDefaults
    let output = FakeOutput()
    let engine = FakeEngine()
    let captioner = Captioner(api: APIClient())
    let f2f: FaceToFace
    var startDelay: Duration = .milliseconds(50)
    var startFails = false
    var starts: [Bool] = [] // openWindow per start
    var permission = MicrophonePermission.State.granted
    var grantOnRequest = true
    var permissionRequests = 0
    var consentNeeded = false
    var consentAsks = 0

    init(their: String = "es") {
        defaults = UserDefaults(suiteName: "f2f-cold-\(UUID().uuidString)")!
        defaults.set("zh", forKey: Prefs.targetLang)
        defaults.set(their, forKey: Prefs.sourceLang)
        f2f = FaceToFace(captioner: captioner, player: SpeechPlayer(output: output), api: nil, defaults: defaults, engine: engine)
        f2f.coldReleaseTimeout = .milliseconds(600)
        f2f.firstSoundTimeout = .milliseconds(600)
        f2f.starter = { [unowned self] config, _, openWindow in
            self.starts.append(openWindow)
            try? await Task.sleep(for: self.startDelay)
            if self.startFails { return nil } // quota, App Attest, microphone: not running
            self.captioner.startForTesting(config: config)
            // As Captioner.start(openTalkWindow:): the stream start opens the window.
            return openWindow ? self.captioner.openTalkWindowAtStartForTesting() : nil
        }
        f2f.microphonePermission = { [unowned self] in self.permission }
        f2f.requestMicrophone = { [unowned self] in
            self.permissionRequests += 1
            try? await Task.sleep(for: .milliseconds(30))
            self.permission = self.grantOnRequest ? .granted : .denied
            return self.grantOnRequest
        }
        f2f.consentRequired = { [unowned self] in self.consentNeeded }
        f2f.onConsentNeeded = { [unowned self] in self.consentAsks += 1 }
    }

    func send(_ event: Captioner.StreamEvent) { captioner.onStreamEvent?(event) }

    /// What the stream answers for a window opened at the stream start: the
    /// user's words, then the closing marker (no opening marker is sent).
    func answerWindow(_ words: String, _ translation: String, into language: String) {
        let close = captioner.lastMarkerForTesting
        send(.tokens([spoken(words, "zh"), translated(translation, into: language, from: "zh")]))
        send(.marker(close))
    }
}

@MainActor
struct NoSeparateStartTests {
    @Test func enteringTheModeNeverStartsTheMicrophone() async {
        let rig = ColdStartRig()
        await rig.f2f.switchMode(to: .faceToFace)
        #expect(rig.starts.isEmpty)
        #expect(!rig.captioner.isRunning)
    }

    @Test func pressFeedbackIsImmediateBeforeListening() {
        let rig = ColdStartRig()
        rig.f2f.press()
        #expect(rig.f2f.talk == .holding) // synchronously, before any start
        #expect(rig.starts.isEmpty)
    }

    @Test func tapBeforeListeningJustStartsListening() async {
        let rig = ColdStartRig()
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning }
        rig.f2f.release(inside: true) // well under 0.3 s
        #expect(rig.captioner.isRunning)
        #expect(rig.f2f.talk == .idle)
        try? await Task.sleep(for: .milliseconds(50))
        #expect(rig.engine.calls.isEmpty)
    }

    @Test func tapReleasedBeforeTheSessionIsUpStillJustListens() async {
        let rig = ColdStartRig()
        rig.startDelay = .milliseconds(300)
        rig.f2f.press()
        try? await Task.sleep(for: .milliseconds(80))
        rig.f2f.release(inside: true)
        await waitFor { rig.captioner.isRunning }
        #expect(rig.captioner.isRunning)
        #expect(rig.f2f.talk == .idle)
        #expect(rig.engine.calls.isEmpty)
    }

    /// The main thread was busy (launch, coming back): touch and lift are
    /// handled one right after the other, before anything could start.
    @Test func aTapHandledInOneGoStillJustListens() async {
        let rig = ColdStartRig()
        let touched = Date.now.addingTimeInterval(-0.4)
        rig.f2f.press(at: touched)
        rig.f2f.release(inside: true, at: touched.addingTimeInterval(0.1))
        await waitFor { rig.captioner.isRunning }
        try? await Task.sleep(for: .milliseconds(50))
        #expect(rig.f2f.talk == .idle) // the lift was lost: the bar stayed "pressed"
        rig.f2f.press()
        #expect(rig.f2f.talk == .holding) // and the next touch is its own
    }

    /// A tap, and right away the hold they speak in, while the microphone is
    /// still opening: the second touch counts.
    @Test func holdingRightAfterATapWhileOpeningSpeaks() async {
        let rig = ColdStartRig()
        rig.startDelay = .milliseconds(300)
        rig.f2f.press()
        try? await Task.sleep(for: .milliseconds(60))
        rig.f2f.release(inside: true)
        #expect(rig.f2f.talk == .idle)
        try? await Task.sleep(for: .milliseconds(60))
        rig.f2f.press()
        #expect(rig.f2f.talk == .holding)
        await waitFor { rig.captioner.isRunning }
        try? await Task.sleep(for: .milliseconds(400))
        #expect(rig.f2f.talk == .holding)
        rig.f2f.release(inside: true)
        #expect(rig.f2f.talk == .preparing)
        try? await Task.sleep(for: .milliseconds(30))
        rig.answerWindow("你好", "Hola", into: "es")
        await waitFor { !rig.output.scheduled.isEmpty }
        #expect(rig.engine.calls == ["Hola"])
        #expect(rig.starts == [true]) // one session
    }

    /// Music plays elsewhere: it has to stop before the microphone opens
    /// (over a second). The bar doesn't claim to listen before it does.
    @Test func aSlowMicrophoneIsShownWhileHolding() async {
        let rig = ColdStartRig()
        rig.startDelay = .milliseconds(700)
        rig.f2f.press()
        try? await Task.sleep(for: .milliseconds(150))
        #expect(!rig.f2f.isOpeningMicrophone) // usually it's open by now: no flicker
        await waitFor { rig.f2f.isOpeningMicrophone }
        #expect(!rig.captioner.isRunning)
        #expect(TalkBarLabel.make(rig.f2f.talk, cancelled: false, theirLanguage: "Spanish", opening: true).title == "Connecting…")
        await waitFor { rig.captioner.isRunning }
        try? await Task.sleep(for: .milliseconds(30))
        #expect(!rig.f2f.isOpeningMicrophone)
        #expect(rig.f2f.talk == .holding)
    }

    /// Two taps while the microphone opens, together longer than a hold: still taps.
    @Test func aDoubleTapWhileOpeningSaysNothing() async {
        let rig = ColdStartRig()
        rig.startDelay = .milliseconds(500)
        for _ in 0..<2 {
            rig.f2f.press()
            try? await Task.sleep(for: .milliseconds(60))
            rig.f2f.release(inside: true)
            try? await Task.sleep(for: .milliseconds(150))
        }
        await waitFor { rig.captioner.isRunning }
        try? await Task.sleep(for: .milliseconds(50))
        #expect(rig.f2f.talk == .idle)
        #expect(rig.engine.calls.isEmpty)
    }

    /// The hold that starts the session is the first utterance, spoken once.
    @Test func firstHoldIsSpokenOnce() async {
        let rig = ColdStartRig()
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning }
        #expect(rig.starts == [true]) // opened with the window
        for _ in 0..<5 { rig.captioner.feedForTesting(Data(count: 3200)) } // buffered until the stream is up
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: true)
        #expect(rig.f2f.talk == .preparing)
        try? await Task.sleep(for: .milliseconds(30))
        rig.answerWindow("你好", "Hola", into: "es")
        await waitFor { !rig.output.scheduled.isEmpty }
        #expect(rig.engine.calls == ["Hola"])
        #expect(rig.engine.languages == ["es"])
        rig.output.finish()
        await waitFor { rig.f2f.talk == .idle }
        #expect(rig.output.scheduled == [Data("Hola".utf8)])
        #expect(rig.engine.calls.count == 1)
    }

    /// The microphone is open, the stream isn't yet: the words wait for it.
    @Test func holdReleasedWhileConnectingIsStillSpoken() async {
        let rig = ColdStartRig()
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning } // the microphone is open
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: true) // finger up while still connecting
        #expect(rig.f2f.talk == .preparing)
        #expect(rig.f2f.isConnecting) // "Connecting…"
        try? await Task.sleep(for: .milliseconds(30))
        rig.answerWindow("你好", "Hola", into: "es")
        await waitFor { !rig.output.scheduled.isEmpty }
        #expect(rig.engine.calls == ["Hola"])
    }

    /// Lifted before the microphone was even open (music had to stop first):
    /// nothing was heard. The user is told, and nothing goes to Soniox that
    /// it could make a word of.
    @Test func holdReleasedBeforeTheMicrophoneIsOpenSaysSo() async {
        let rig = ColdStartRig()
        rig.startDelay = .milliseconds(700)
        rig.f2f.press()
        try? await Task.sleep(for: .milliseconds(400))
        rig.f2f.release(inside: true)
        await waitFor { rig.captioner.isRunning }
        for _ in 0..<5 { rig.captioner.feedForTesting(Data(count: 3200)) }
        try? await Task.sleep(for: .milliseconds(60))
        #expect(rig.f2f.talk == .idle)
        #expect(rig.f2f.notice?.isEmpty == false)
        #expect(rig.engine.calls.isEmpty)
        #expect(rig.captioner.isRunning) // it listens now, like after a tap
        #expect(!rig.captioner.pendingForTesting.contains { if case .finalize = $0 { true } else { false } })
    }

    /// Chosen: sliding off cancels the words, but the touch still started
    /// listening (like a tap).
    @Test func slideOffWhileConnectingCancelsTheWordsButKeepsListening() async {
        let rig = ColdStartRig()
        rig.startDelay = .milliseconds(300)
        rig.f2f.press()
        rig.f2f.move(inside: false)
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: false)
        await waitFor { rig.captioner.isRunning }
        #expect(rig.captioner.isRunning)
        #expect(rig.f2f.talk == .idle)
        #expect(rig.engine.calls.isEmpty)
    }

    @Test func microphonePromptMidHoldIsNotAnUtterance() async {
        let rig = ColdStartRig()
        rig.permission = .undetermined
        rig.f2f.press()
        rig.f2f.touchCancelledBySystem() // the system prompt took the touch
        await waitFor { rig.captioner.isRunning }
        #expect(rig.permissionRequests == 1)
        #expect(rig.starts == [false]) // listening only
        #expect(rig.engine.calls.isEmpty)
        #expect(rig.f2f.talk == .idle)
    }

    @Test func microphoneRefusedLeavesTheBarUsable() async {
        let rig = ColdStartRig()
        rig.permission = .undetermined
        rig.grantOnRequest = false
        rig.f2f.press()
        await waitFor { rig.permissionRequests == 1 }
        try? await Task.sleep(for: .milliseconds(80))
        #expect(!rig.captioner.isRunning)
        #expect(rig.starts.isEmpty)
        #expect(rig.f2f.talk == .idle)
    }

    /// Quota used up, App Attest, microphone denied: the start fails; the
    /// bar is free again (the paywall / message come from the captioner).
    @Test func failedStartFreesTheBar() async {
        let rig = ColdStartRig()
        rig.startFails = true
        rig.f2f.press()
        await waitFor { !rig.starts.isEmpty }
        try? await Task.sleep(for: .milliseconds(100))
        #expect(!rig.captioner.isRunning)
        #expect(rig.f2f.talk == .idle)
        rig.f2f.release(inside: true) // the finger lifting later changes nothing
        #expect(rig.engine.calls.isEmpty)
        rig.startFails = false
        rig.f2f.press() // usable again
        await waitFor { rig.captioner.isRunning }
        #expect(rig.captioner.isRunning)
    }

    @Test func consentIsAskedAfterTheTouchNotDuringIt() async {
        let rig = ColdStartRig()
        rig.consentNeeded = true
        rig.f2f.press()
        #expect(rig.consentAsks == 0) // not mid-hold
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: true)
        #expect(rig.consentAsks == 1)
        #expect(rig.starts.isEmpty) // nothing captured before consent
        #expect(!rig.captioner.isRunning)
        #expect(rig.f2f.talk == .idle)
    }

    /// No connection ever: the bounded wait ends, the bar frees itself and says why.
    @Test func neverConnectedEndsWithANotice() async {
        let rig = ColdStartRig()
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning }
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: true)
        #expect(rig.f2f.talk == .preparing)
        await waitFor { rig.f2f.talk == .idle }
        #expect(rig.f2f.talk == .idle)
        #expect(rig.f2f.notice == String(localized: "Couldn’t connect yet. Check the network; CatchLine keeps trying."))
        #expect(rig.captioner.isRunning) // still trying in the background
    }

    @Test func autoLanguageStillAsksAfterTheFirstHold() async {
        let rig = ColdStartRig(their: Language.auto)
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning }
        for _ in 0..<5 { rig.captioner.feedForTesting(Data(count: 3200)) }
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: true)
        try? await Task.sleep(for: .milliseconds(30))
        let close = rig.captioner.lastMarkerForTesting
        rig.send(.tokens([SonioxToken(text: "请问", isFinal: true, translationStatus: "none", language: "zh")]))
        rig.send(.marker(close))
        await waitFor { rig.f2f.pendingPick != nil }
        #expect(rig.f2f.pendingPick?.original == "请问")
    }
}

@MainActor
struct OneLanguageModelTests {
    @Test func headerIsTheirsLeftMineRightInBothModes() {
        let caption = LanguagePairDisplay.make(mode: .captions, picked: "es", mine: "zh", faceToFaceTheirs: "")
        #expect(caption.theirs == Language(code: "es").name)
        #expect(caption.mine == Language(code: "zh").name)
        #expect(caption.arrow == "arrow.right") // one way
        #expect(caption.canSwap)

        let face = LanguagePairDisplay.make(mode: .faceToFace, picked: "es", mine: "zh", faceToFaceTheirs: Language(code: "es").name)
        #expect(face.theirs == Language(code: "es").name)
        #expect(face.mine == Language(code: "zh").name)
        #expect(face.arrow == "arrow.left.and.right") // two way, not a button
        #expect(!face.canSwap)
    }

    @Test func swapOnlyWhereItDoesSomething() {
        #expect(!LanguagePairDisplay.make(mode: .captions, picked: Language.auto, mine: "zh", faceToFaceTheirs: "").canSwap)
        let same = LanguagePairDisplay.make(mode: .captions, picked: "zh", mine: "zh", faceToFaceTheirs: "")
        #expect(!same.canSwap)
        #expect(same.captionsOnly)
    }

    /// Both modes' sheet and the quick picker list their language in one order.
    @Test func oneShortListForSheetAndQuickPicker() {
        let list = RecentLanguages.shortList(recent: "fr,es", myLanguage: "zh", current: "ja")
        #expect(Array(list.prefix(2)) == ["fr", "es"])
        #expect(list.contains("ja"))
        #expect(!list.contains("zh"))
    }

    @Test func aManualPickIsSharedByBothModesAndKept() {
        let rig = ColdStartRig(their: Language.auto)
        let settings = CaptionSettings(sourceLang: Language.auto, targetLang: "zh", terms: "", background: "")
        rig.f2f.setTheirLanguage("fr", settings: settings)
        #expect(rig.defaults.string(forKey: Prefs.sourceLang) == "fr") // the one setting
        #expect(RecentLanguages.decode(rig.defaults.string(forKey: Prefs.recentTheirLangs) ?? "").first == "fr")
        #expect(rig.f2f.theirLanguage == "fr")
        // Caption mode reads the same setting.
        let caption = CaptionSettings(sourceLang: rig.defaults.string(forKey: Prefs.sourceLang)!, targetLang: "zh", terms: "", background: "")
        #expect(caption.sonioxConfig().languageHints == ["fr"])
    }

    @Test func aDetectedLanguageIsForThisSessionOnly() async {
        let rig = ColdStartRig(their: Language.auto)
        await rig.f2f.startListening()
        #expect(rig.captioner.isRunning)
        rig.send(.tokens([spoken("Muchas gracias, señor", "es"), SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)]))
        #expect(rig.f2f.detectedTheirLanguage == "es")
        #expect(rig.f2f.theirLanguage == "es")
        #expect(rig.f2f.theirLanguageLabel == String(localized: "Auto · \(Language(code: "es").name)"))
        #expect(rig.defaults.string(forKey: Prefs.sourceLang) == Language.auto) // not written back
        #expect(rig.captioner.config?.isTwoWay == true)
        rig.f2f.resetSession() // the session ends
        #expect(rig.f2f.detectedTheirLanguage == nil)
        #expect(rig.f2f.theirLanguageLabel == String(localized: "Auto"))
    }

    @Test func sameLanguageNeverOpensATwoWayStream() {
        let rig = ColdStartRig(their: "zh") // their language = mine
        #expect(rig.f2f.theirLanguage == Language.auto)
        let settings = CaptionSettings(sourceLang: "zh", targetLang: "zh", terms: "", background: "")
        #expect(!rig.f2f.config(for: settings).isTwoWay)
        #expect(rig.f2f.theirLanguageLabel == String(localized: "Auto"))
    }

    @Test func build6FaceToFaceLanguageMovesIntoTheSharedSetting() {
        let defaults = UserDefaults(suiteName: "migrate-\(UUID().uuidString)")!
        defaults.set("es", forKey: Prefs.legacyTheirLang)
        #expect(Prefs.migrateTheirLanguage(defaults))
        #expect(defaults.string(forKey: Prefs.sourceLang) == "es") // counted as picked
        #expect(defaults.string(forKey: Prefs.legacyTheirLang) == nil)

        let picked = UserDefaults(suiteName: "migrate-\(UUID().uuidString)")!
        picked.set("fr", forKey: Prefs.sourceLang)
        picked.set("es", forKey: Prefs.legacyTheirLang)
        #expect(!Prefs.migrateTheirLanguage(picked)) // caption mode's own pick wins
        #expect(picked.string(forKey: Prefs.sourceLang) == "fr")
        #expect(picked.string(forKey: Prefs.legacyTheirLang) == nil)
    }

    /// Caption mode's Auto is unchanged: continuous auto-detect, one-way.
    @Test func captionModeAutoIsUnchanged() {
        let config = CaptionSettings(sourceLang: Language.auto, targetLang: "zh", terms: "", background: "").sonioxConfig()
        #expect(config.translation == .init(targetLanguage: "zh"))
        #expect(config.languageHints.first == "zh")
    }

    @Test func barTextBeforeListening() {
        let label = TalkBarLabel.make(.idle, cancelled: false, theirLanguage: "Spanish", listening: false)
        #expect(label == TalkBarLabel(title: "Hold and Speak", subtitle: "or tap to just listen", icon: "megaphone.fill"))
        #expect(TalkBarLabel.make(.idle, cancelled: false, theirLanguage: "Spanish", listening: true).subtitle == "Release to say it aloud in Spanish")
        #expect(TalkBarLabel.make(.preparing, cancelled: false, theirLanguage: nil, connecting: true).title == "Connecting…")
    }
}
