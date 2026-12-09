import Foundation
import Observation

/// Face-to-face mode (面对面, docs/face-to-face/requirements.md): the user
/// holds the talk bar and speaks; on release the phone reads the translation
/// aloud in the other person's language. The other person just talks; their
/// words are captioned like in caption mode.
///
/// Sits beside `Captioner`: the captioner keeps the microphone and stream
/// running (and the transcript), this decides what to speak and when.
@MainActor
@Observable
final class FaceToFace {
    enum TalkState: Equatable {
        case idle
        case holding
        /// The finger slid off the bar: releasing cancels.
        case cancelArmed
        /// Released; waiting for the last words, the translation and the voice.
        case preparing
        case speaking
    }

    /// One sentence for the other person.
    struct Sentence: Equatable, Identifiable {
        let id: String
        let text: String
        let language: String
    }

    /// The user spoke before the other person's language was known: ask which
    /// language, then translate and speak those words without a repeat.
    struct PendingPick: Identifiable {
        let id = UUID()
        let audio: [Data]
        let original: String
        let rowIDs: Set<Int>
    }

    private(set) var talk: TalkState = .idle
    var pendingPick: PendingPick?
    private(set) var fullScreen: Sentence?
    /// The row whose full-screen button carries the "Too noisy to hear?" tip.
    private(set) var tipRowID: Int?
    /// A short message for the user (e.g. "didn't catch that").
    var notice: String?
    /// Release → first sound of the last sentence, for measurements.
    private(set) var lastLatency: TimeInterval?
    private(set) var lastEngine: SpeechEngineKind?

    var playingID: String? { player.playingKey }

    @ObservationIgnored let captioner: Captioner
    @ObservationIgnored let player: SpeechPlayer
    @ObservationIgnored private let api: APIClient?
    @ObservationIgnored private var engines: [SpeechEngineKind: SpeechEngine] = [:]
    @ObservationIgnored private var engineOverride: SpeechEngine?
    @ObservationIgnored private let defaults: UserDefaults
    @ObservationIgnored private var gesture = HoldGesture()
    @ObservationIgnored private var slicer: UtteranceSlicer?
    @ObservationIgnored private var presynthesized: [AsyncThrowingStream<Data, Error>] = []
    /// The talk window's `finalize` ids: the held caption row opens and
    /// closes exactly there (one hold = one row, F2F-04).
    @ObservationIgnored private var holdMarkers: (open: Int, close: Int?)?
    @ObservationIgnored private var detector: TheirLanguageDetector?
    /// Languages Soniox refused to pair with the user's this session.
    @ObservationIgnored private var unsupported: Set<String> = []
    @ObservationIgnored private var sentencesByRow: [Int: Sentence] = [:]
    @ObservationIgnored private var cache: [String: Data] = [:]
    @ObservationIgnored private var releasedAt: Date?
    @ObservationIgnored private var timeout: Task<Void, Never>?
    @ObservationIgnored private var unmute: Task<Void, Never>?
    @ObservationIgnored private var currentSentence: String?

    /// How long to wait for the closing `<fin>` and translation after release.
    @ObservationIgnored var releaseTimeout: Duration = .seconds(4)
    /// Includes a reconnect when the user's words are sent again.
    @ObservationIgnored var replayTimeout: Duration = .seconds(8)
    /// Safety net (release → sound must never hang): once a sentence is
    /// handed to the player, no sound by then means give up on it — stop,
    /// bar back to idle, a short notice; the row's speaker can retry.
    /// Normal is ~0.6 s (Soniox) / ~0.3 s (system voice); the engines' own
    /// fallbacks (Soniox 2.5 s → system voice, system voice 3 s) fit inside.
    @ObservationIgnored var firstSoundTimeout: Duration = .seconds(6)
    @ObservationIgnored private var soundWatchdog: Task<Void, Never>?
    /// Inside `startPlayback`: the player's stop-before-play isn't an ending.
    @ObservationIgnored private var switchingPlayback = false
    /// Keep the microphone muted briefly after speaking (room echo).
    static let muteTail: Duration = .milliseconds(300)

    @ObservationIgnored private var tipRule: FullScreenTipRule
    /// The screen shows the one-time mode chooser card (the tip waits).
    @ObservationIgnored var chooserVisible = false
    /// The sentence most recently handed to the player.
    @ObservationIgnored private var playbackKey: String?

    init(captioner: Captioner, player: SpeechPlayer, api: APIClient?, defaults: UserDefaults = .standard, engine: SpeechEngine? = nil) {
        self.captioner = captioner
        self.player = player
        self.api = api
        self.defaults = defaults
        engineOverride = engine
        tipRule = FullScreenTipRule(
            displays: defaults.integer(forKey: Prefs.fullScreenTipDisplays),
            finished: defaults.bool(forKey: Prefs.fullScreenTipFinished)
        )
        captioner.onStreamEvent = { [weak self] in self?.handle($0) }
        captioner.onTwoWayUnsupported = { [weak self] in self?.twoWayRefused($0) }
        player.onPlayingChanged = { [weak self] in self?.playingChanged($0) }
        player.onFirstSound = { [weak self] in self?.firstSound($0) }
    }

    // MARK: - Languages

    // One language model for both modes (2026-12-07): "their language" is the
    // shared setting `Prefs.sourceLang` — Auto, or a language picked by hand
    // in either mode. In face to face, Auto means "find out this session": a
    // detected language lives in `detectedTheirLanguage` only and is never
    // written back; the next session starts at Auto again.

    var myLanguage: String { defaults.string(forKey: Prefs.targetLang) ?? Language.systemTarget }
    /// The shared setting as picked by hand (or Auto).
    var pickedTheirLanguage: String { defaults.string(forKey: Prefs.sourceLang) ?? Language.auto }
    /// Found automatically this session (Auto only).
    private(set) var detectedTheirLanguage: String?
    var recentTheirLanguages: String { defaults.string(forKey: Prefs.recentTheirLangs) ?? "" }

    /// The other person's language for this session: picked by hand, else
    /// detected this session, else Auto. Face to face needs two different
    /// languages, so a pick equal to mine counts as Auto (no two-way stream
    /// with the same language twice), as does a pair Soniox refused.
    var theirLanguage: String {
        let picked = pickedTheirLanguage
        if picked != Language.auto, picked != myLanguage, !unsupported.contains(picked) { return picked }
        if let detected = detectedTheirLanguage, detected != myLanguage, !unsupported.contains(detected) { return detected }
        return Language.auto
    }

    /// What the header shows on the left in face to face: "Spanish",
    /// "Auto · Spanish" (detected this session) or "Auto".
    var theirLanguageLabel: String {
        let picked = pickedTheirLanguage
        if picked != Language.auto, picked != myLanguage, !unsupported.contains(picked) { return Language(code: picked).name }
        if let detected = detectedTheirLanguage, theirLanguage == detected {
            return String(localized: "Auto · \(Language(code: detected).name)")
        }
        return String(localized: "Auto")
    }

    /// The language the running session was last configured for.
    @ObservationIgnored private var appliedTheirLanguage: String?

    func config(for settings: CaptionSettings) -> SonioxConfig {
        settings.faceToFaceConfig(theirs: theirLanguage, recent: RecentLanguages.decode(recentTheirLanguages))
    }

    func fallbackConfig(for settings: CaptionSettings) -> SonioxConfig {
        settings.faceToFaceConfig(theirs: Language.auto, recent: RecentLanguages.decode(recentTheirLanguages))
    }

    /// A pick by hand (the shared language sheet writes the setting itself
    /// and calls `theirLanguageSettingChanged`).
    func setTheirLanguage(_ code: String, settings: CaptionSettings) {
        remember(code)
        theirLanguageSettingChanged(settings: settings)
    }

    /// The shared "their language" (or my language) setting changed. Only
    /// does something if the language this session uses actually changes.
    func theirLanguageSettingChanged(settings: CaptionSettings) {
        let language = theirLanguage
        // Load the voice as soon as the language is known (also when not listening yet).
        if language != Language.auto { engine.prepare(language: language) }
        guard captioner.isRunning, captioner.isFaceToFace, language != appliedTheirLanguage else { return }
        // Whatever was held, waiting or playing belongs to the old language.
        let waiting = pendingPick
        abandonUtterance()
        if language == Language.auto { detectedTheirLanguage = nil }
        if let waiting, language != Language.auto {
            // Words spoken while the language was unknown: say them in the new one.
            pendingPick = nil
            detector = nil
            translateAgain(waiting, into: language)
            return
        }
        sessionLanguageChanged(settings: settings)
    }

    /// Drops the current hold / sentence entirely: collector, markers, early
    /// synthesis, timers, playback, the held row. The bar is usable at once.
    private func abandonUtterance() {
        timeout?.cancel()
        soundWatchdog?.cancel()
        slicer = nil
        presynthesized = []
        holdMarkers = nil
        captioner.transcript.endHold()
        if gesture.isPressed { gesture = HoldGesture() } // its release is ignored
        talk = .idle // before stopping: a deliberate stop isn't a failure
        player.stop()
        currentSentence = nil
        releasedAt = nil
    }

    // MARK: - Session

    /// Start listening (a tap on the bar, or after the consent / permission
    /// prompts). Nothing is spoken.
    func start(settings: CaptionSettings) async {
        resetSession()
        _ = await openSession(config(for: settings), fallbackConfig(for: settings), openWindow: false)
        if captioner.isRunning { sessionStarted() }
    }

    func startListening() async {
        await start(settings: storedSettings())
    }

    /// Opens the face-to-face session. `openWindow`: the hold that started it
    /// is already the first utterance; returns its opening marker.
    private func openSession(_ config: SonioxConfig, _ fallback: SonioxConfig?, openWindow: Bool) async -> Int? {
        if let starter { return await starter(config, fallback, openWindow) }
        return await captioner.start(config: config, faceToFace: true, twoWayFallback: fallback,
                                     keepTranscript: true, openTalkWindow: openWindow)
    }

    /// Tests: replaces `Captioner.start` (no microphone or network).
    @ObservationIgnored var starter: ((SonioxConfig, SonioxConfig?, Bool) async -> Int?)?

    /// China mainland storefront without the cross-border consent yet: the
    /// microphone can't start until the user agrees (asked after the touch).
    @ObservationIgnored var consentRequired: () -> Bool = { false }
    /// Shows the consent alert; agreeing starts listening (nothing spoken).
    @ObservationIgnored var onConsentNeeded: (() -> Void)?
    @ObservationIgnored var microphonePermission: () -> MicrophonePermission.State = { MicrophonePermission.state }
    @ObservationIgnored var requestMicrophone: () async -> Bool = { await MicrophonePermission.request() }

    /// Settings as stored (languages, keywords), listening or not.
    private func storedSettings() -> CaptionSettings {
        CaptionSettings(
            sourceLang: defaults.string(forKey: Prefs.sourceLang) ?? Language.auto,
            targetLang: myLanguage,
            terms: defaults.string(forKey: Prefs.terms) ?? "",
            background: defaults.string(forKey: Prefs.background) ?? ""
        )
    }

    /// Captions ↔ face to face (2026-12-07): the two modes are separate
    /// sessions. Switching while listening stops it exactly like Stop
    /// (microphone off, lease settled, playback and any hold or sentence
    /// dropped) and lands in the other mode not listening; nothing restarts.
    /// Captions on screen stay.
    func switchMode(to mode: CaptionMode) async {
        #if DEBUG
        SelfTest.mark("mode.switch", ["to": mode.rawValue, "listening": captioner.isRunning])
        defer { SelfTest.mark("mode.switch_done", ["listening": captioner.isRunning]) }
        #endif
        if cold == .starting { abortColdStart = true } // a hold was starting a session
        if mode == .faceToFace { warmUpVoice() }
        guard captioner.isRunning else {
            if cold != .starting { resetSession() }
            return
        }
        resetSession()
        await captioner.stop()
    }

    /// Face to face is on screen: get their language's voice ready, so the
    /// first sentence doesn't wait for it (it takes 0.5–2.5 s to load on an
    /// iPhone 11, by language). Nothing is played and no microphone opens.
    /// With their language on Auto there's nothing to load until it's known.
    func warmUpVoice() {
        if theirLanguage != Language.auto { engine.prepare(language: theirLanguage) }
    }

    /// The mode changed while a hold was still opening the session: close it again.
    @ObservationIgnored private var abortColdStart = false

    /// Listening stopped (or face to face left).
    func resetSession() {
        talk = .idle
        player.stop()
        timeout?.cancel()
        soundWatchdog?.cancel()
        slicer = nil
        presynthesized = []
        pendingPick = nil
        fullScreen = nil
        detector = nil
        gesture = HoldGesture()
        holdMarkers = nil
        tipRowID = nil
        captioner.transcript.endHold()
        talk = .idle
        captioner.micMuted = false
        // A detected language and refused pairs belong to the session that found them.
        detectedTheirLanguage = nil
        unsupported = []
        appliedTheirLanguage = nil
        cold = .none
        pendingRelease = nil
    }

    private func sessionStarted() {
        appliedTheirLanguage = theirLanguage
        detector = theirLanguage == Language.auto ? TheirLanguageDetector(myLanguage: myLanguage) : nil
        if theirLanguage != Language.auto { engine.prepare(language: theirLanguage) }
        player.prepare()
    }

    private func sessionLanguageChanged(settings: CaptionSettings) {
        guard captioner.isRunning, captioner.isFaceToFace else { return }
        appliedTheirLanguage = theirLanguage
        detector = theirLanguage == Language.auto ? TheirLanguageDetector(myLanguage: myLanguage) : nil
        captioner.reconfigure(config(for: settings), twoWayFallback: fallbackConfig(for: settings))
        // Load the voice now, so the first sentence in this language isn't slow.
        if theirLanguage != Language.auto { engine.prepare(language: theirLanguage) }
    }

    /// A language picked by hand: the shared setting for both modes.
    private func remember(_ code: String) {
        defaults.set(code, forKey: Prefs.sourceLang)
        RecentLanguages.remember(code, in: defaults)
    }

    // MARK: - Starting from the talk bar (2026-12-07: no separate Start)

    private enum ColdStart { case none, starting, waitingForConsent, askingPermission }
    @ObservationIgnored private var cold = ColdStart.none
    /// The finger lifted before the session was up.
    @ObservationIgnored private var pendingRelease: (inside: Bool, at: Date)?
    /// The utterance that started the session waits on a connection too:
    /// lease (~0.2–1 s) + socket (~0.6 s) + the buffered audio + finalize
    /// (~0.3 s) + translation (~0.3 s) is ~2–3 s on a decent network; 10 s
    /// bounds a slow one, then the bar frees itself.
    @ObservationIgnored var coldReleaseTimeout: Duration = .seconds(10)
    /// The current hold started the session (longer wait, "connecting" state).
    @ObservationIgnored private var holdStartedSession = false

    /// Not listening yet: the touch starts the session. A hold is also the
    /// first utterance (its audio is captured from the start and sent once
    /// the stream is up); a tap just starts listening.
    private func coldPress(at date: Date) {
        guard cold == .none, captioner.status != .stopping else { return }
        gesture.press(at: date)
        talk = .holding
        if notice != nil { notice = nil }
        if consentRequired() {
            cold = .waitingForConsent // asked after the touch, never mid-hold
            return
        }
        switch microphonePermission() {
        case .undetermined:
            // The system prompt is about to take the touch away: this touch
            // can't be an utterance. Listening starts once access is granted.
            cold = .askingPermission
            Task { [weak self] in
                guard let self else { return }
                let granted = await self.requestMicrophone()
                self.cold = .none
                self.gesture = HoldGesture()
                self.talk = .idle
                if granted { await self.startListening() }
            }
            return
        case .denied, .granted:
            break // denied: Captioner.start shows how to turn it on
        }
        cold = .starting
        Task { [weak self] in await self?.coldStart() }
    }

    private func coldStart() async {
        let settings = storedSettings()
        // The previous session's leftovers go, this touch stays (it may even
        // be over already, if the main thread was busy).
        let (keepGesture, keepTalk, keepRelease) = (gesture, talk, pendingRelease)
        resetSession()
        (gesture, talk, pendingRelease) = (keepGesture, keepTalk, keepRelease)
        cold = .starting
        abortColdStart = false
        warmUpVoice() // if it isn't ready yet: while the microphone opens and the user speaks
        let slow = Task { [weak self] in
            try? await Task.sleep(for: .milliseconds(300))
            if !Task.isCancelled { self?.isOpeningMicrophone = true }
        }
        let open = await openSession(config(for: settings), fallbackConfig(for: settings), openWindow: true)
        slow.cancel()
        isOpeningMicrophone = false
        cold = .none
        if abortColdStart {
            // Switched to the other mode meanwhile: that ends this session too.
            abortColdStart = false
            resetSession()
            if captioner.isRunning { await captioner.stop() }
            return
        }
        guard captioner.isRunning, let open else {
            // Quota, App Attest, microphone…: Captioner says why; free the bar.
            gesture = HoldGesture()
            pendingRelease = nil
            talk = .idle
            return
        }
        sessionStarted()
        holdStartedSession = true
        // The stream's start is this window's opening (no `finalize` is sent
        // for it): the collector and the held row start right away.
        var slicer = UtteranceSlicer(openMarker: open, myLanguage: myLanguage, expectsTranslation: captioner.config?.isTwoWay == true)
        slicer.reached(marker: open)
        self.slicer = slicer
        holdMarkers = (open, nil)
        captioner.transcript.beginHold(language: myLanguage)
        presynthesized = []
        if let release = pendingRelease {
            // Lifted before the microphone was open: none of it was heard. No
            // `finalize` over what came after (Soniox can invent a word there).
            pendingRelease = nil
            var touch = gesture
            let spoke = touch.release(at: release.at, inside: release.inside) == .speak
            finishRelease(inside: false, at: release.at)
            if spoke { notice = String(localized: "Didn’t catch that. Hold the bar and speak again.") }
        }
    }

    // MARK: - Talk bar (F2F-04)

    /// Finger down. Only cheap, order-critical work happens here; the talk
    /// bar has already shown the press and played the haptic itself, and
    /// anything slower (stopping playback, warming the voice) runs right after.
    ///
    /// `at`: when the finger actually touched (the touch's own timestamp), so
    /// a busy main thread can't stretch a tap into a hold (see `release`).
    func press(at date: Date = .now) {
        #if DEBUG
        SelfTest.mark("f2f.press", ["listening": captioner.isRunning])
        #endif
        if cold == .starting, pendingRelease != nil {
            // Touched again while the microphone still opens: a tap, and now
            // the hold they speak in. This touch takes over.
            pendingRelease = nil
            gesture = HoldGesture()
            gesture.press(at: date)
            talk = .holding
            return
        }
        guard !gesture.isPressed else { return }
        guard captioner.isRunning else { return coldPress(at: date) }
        guard captioner.isFaceToFace else { return }
        holdStartedSession = false
        gesture.press(at: date)
        talk = .holding
        if tipRowID != nil { tipRowID = nil } // not while holding the bar
        guard let open = captioner.pressToTalk() else { return }
        timeout?.cancel()
        if notice != nil { notice = nil }
        slicer = UtteranceSlicer(openMarker: open, myLanguage: myLanguage, expectsTranslation: captioner.config?.isTwoWay == true)
        holdMarkers = (open, nil)
        presynthesized = []
        let language = theirLanguage
        Task { @MainActor [weak self] in
            guard let self else { return }
            self.player.stop()
            if language != Language.auto { self.engine.prepare(language: language) }
        }
    }

    /// Returns true when the finger crossed the bar's edge (for a haptic tick).
    @discardableResult
    func move(inside: Bool) -> Bool {
        guard gesture.move(inside: inside) else { return false }
        talk = inside ? .holding : .cancelArmed
        return true
    }

    /// `at`: when the finger actually lifted. A cold start keeps the main
    /// thread busy starting the microphone, so the lift of a quick tap can be
    /// handled 0.3 s+ late; timed by handling, that tap read as a hold, sent a
    /// `finalize` over silence and Soniox invented a word (self-test
    /// 2026-12-08: "的。" before anyone spoke, then "which language?").
    func release(inside: Bool, at now: Date = .now) {
        guard gesture.isPressed else { return }
        switch cold {
        case .starting:
            // The session isn't up yet: finish once it is (the audio is safe).
            pendingRelease = (inside, now)
            var probe = gesture
            talk = probe.release(at: now, inside: inside) == .speak ? .preparing : .idle
        case .waitingForConsent:
            cold = .none
            gesture = HoldGesture()
            talk = .idle
            onConsentNeeded?() // agreeing starts listening; nothing is spoken
        case .askingPermission:
            break // the permission prompt took the touch; handled there
        case .none:
            finishRelease(inside: inside, at: now)
        }
    }

    /// The system took the touch (an alert, a call): not an utterance, and
    /// not a "Cancelled" either.
    func touchCancelledBySystem() {
        guard gesture.isPressed, cold != .askingPermission else { return }
        release(inside: false)
    }

    private func finishRelease(inside: Bool, at date: Date) {
        guard gesture.isPressed else { return }
        let outcome = gesture.release(at: date, inside: inside)
        #if DEBUG
        SelfTest.mark("f2f.release", ["outcome": "\(outcome)", "inside": inside])
        #endif
        if outcome != .speak, holdStartedSession {
            // Tap / slide-off of the touch that started the session: it just
            // listens. No closing `finalize` over what is mostly silence.
            captioner.dropTalkWindow()
            holdMarkers = nil
            captioner.transcript.endHold()
            slicer = nil
            presynthesized = []
            talk = .idle
            return
        }
        let close = captioner.releaseToTalk()
        if let close, let open = holdMarkers?.open { holdMarkers = (open, close) }
        guard outcome == .speak, let close, slicer != nil else {
            // Tap or slide-off: nothing is said. If the touch started the
            // session, it keeps listening (a tap means "just listen").
            slicer = nil
            presynthesized = []
            talk = .idle
            return
        }
        slicer?.released(closeMarker: close)
        releasedAt = date
        talk = .preparing
        armTimeout(holdStartedSession ? coldReleaseTimeout : releaseTimeout)
        finishIfComplete()
    }

    /// The hold that starts listening waits noticeably long for the
    /// microphone. Usually it opens in ~0.16 s; while another app plays
    /// something that has to stop first: ~1.2 s (iPhone 11 Pro Max, Safari).
    /// What's said before is lost, so the bar must not say "Listening…" yet.
    private(set) var isOpeningMicrophone = false

    /// Released, and the session started by this hold isn't connected yet.
    var isConnecting: Bool {
        talk == .preparing && [.idle, .starting, .reconnecting].contains(captioner.status) && holdStartedSession
    }

    // MARK: - Stream events

    private func handle(_ event: Captioner.StreamEvent) {
        switch event {
        case let .tokens(tokens):
            if let language = detector?.observe(tokens) {
                // The detector keeps listening after it locks: two sentences
                // in another language switch (TheirLanguageDetector).
                if theirLanguage == Language.auto {
                    theirLanguageFound(language)
                } else if pickedTheirLanguage == Language.auto, detectedTheirLanguage != language {
                    theirLanguageSwitched(to: language)
                }
            }
            guard var slicer else { return }
            slicer.apply(tokens)
            if talk == .holding || talk == .cancelArmed, let piece = slicer.takeFinishedSentences() {
                // Already final while the finger is down: start the voice early.
                // The pieces play back to back as one utterance.
                presynthesized.append(engine.synthesize(piece, language: theirLanguage))
                engine.prepare(language: theirLanguage)
            }
            self.slicer = slicer
            finishIfComplete()
        case let .marker(id):
            // The held row spans exactly the window between the two markers.
            if let markers = holdMarkers {
                if id == markers.open { captioner.transcript.beginHold(language: myLanguage) }
                if id == markers.close {
                    captioner.transcript.stopHoldSpeech()
                    holdMarkers = nil
                    // Nothing waits for late translation (cancelled / too short).
                    if slicer == nil { captioner.transcript.endHold() }
                }
            }
            slicer?.reached(marker: id)
            finishIfComplete()
        }
    }

    /// The row the current hold's words went into (one hold, one row).
    private var heldRows: Set<Int> {
        captioner.transcript.holdRowID.map { [$0] } ?? []
    }

    private func finishIfComplete(force: Bool = false) {
        guard talk == .preparing else { return }
        guard let slicer else {
            // Nothing left to wait for (e.g. the stream config changed under
            // it): never stay in "Preparing…".
            if force, !player.isPlaying { talk = .idle }
            return
        }
        guard force || slicer.isComplete else { return }
        timeout?.cancel()
        self.slicer = nil
        var done = slicer
        let rows = heldRows
        captioner.transcript.endHold()
        guard done.hasSpeech else {
            presynthesized = []
            talk = .idle
            // Never connected (or lost it): say so rather than "didn't catch that".
            notice = ![.live, .waiting, .interrupted].contains(captioner.status)
                ? String(localized: "Couldn’t connect yet. Check the network; CatchLine keeps trying.")
                : String(localized: "Didn’t catch that. Hold the bar and speak again.")
            return
        }
        if !done.expectsTranslation {
            // Their language unknown: the words came back untranslated.
            let pick = PendingPick(audio: captioner.takeTalkWindow(), original: done.original, rowIDs: rows)
            talk = .idle
            if theirLanguage != Language.auto, !unsupported.contains(theirLanguage) {
                translateAgain(pick, into: theirLanguage)
            } else {
                pendingPick = pick
                #if DEBUG
                SelfTest.mark("f2f.ask_language", ["original": pick.original])
                #endif
            }
            return
        }
        var segments = presynthesized
        presynthesized = []
        if let rest = done.takeRest() { segments.append(engine.synthesize(rest, language: theirLanguage)) }
        let text = done.translation.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !segments.isEmpty, !text.isEmpty else {
            talk = .idle
            notice = String(localized: "Didn’t catch that. Hold the bar and speak again.")
            return
        }
        let sentence = Sentence(id: UUID().uuidString, text: text, language: theirLanguage)
        for row in rows { sentencesByRow[row] = sentence }
        play(sentence, segments: segments)
    }

    private func armTimeout(_ duration: Duration) {
        timeout?.cancel()
        timeout = Task { [weak self] in
            try? await Task.sleep(for: duration)
            guard !Task.isCancelled else { return }
            self?.finishIfComplete(force: true)
        }
    }

    // MARK: - Their language

    /// Auto had locked a language, but they keep speaking another one: use it
    /// for the rest of the session (still not written to the setting).
    private func theirLanguageSwitched(to language: String) {
        guard !unsupported.contains(language), language != myLanguage else { return }
        print("[f2f] their language switched:", detectedTheirLanguage ?? "?", "→", language)
        #if DEBUG
        SelfTest.mark("f2f.their_language_switch", ["lang": language])
        #endif
        detectedTheirLanguage = language
        appliedTheirLanguage = language
        RecentLanguages.remember(language, in: defaults)
        reconfigureTwoWay()
    }

    private func theirLanguageFound(_ language: String) {
        guard theirLanguage == Language.auto, !unsupported.contains(language) else { return }
        print("[f2f] their language:", language)
        #if DEBUG
        SelfTest.mark("f2f.their_language", ["lang": language])
        #endif
        // This session only: never written to the setting (Auto stays Auto).
        detectedTheirLanguage = language
        appliedTheirLanguage = language
        RecentLanguages.remember(language, in: defaults) // ordering of the lists only
        if let pick = pendingPick {
            pendingPick = nil
            translateAgain(pick, into: language)
        } else {
            reconfigureTwoWay()
        }
    }

    /// The quick picker's answer (F2F-02).
    func pick(_ language: String) {
        guard let pick = pendingPick else { return }
        pendingPick = nil
        remember(language) // picked by hand: shared with caption mode, kept
        detector = nil
        appliedTheirLanguage = theirLanguage
        translateAgain(pick, into: language)
    }

    func dismissPick() {
        pendingPick = nil
    }

    /// Reopens the stream two-way and sends the user's words again first, so
    /// they're translated and spoken without saying them twice.
    private func translateAgain(_ pick: PendingPick, into language: String) {
        guard let settings = currentSettings() else { return }
        captioner.transcript.removeRows(pick.rowIDs)
        let markers = captioner.reconfigure(config(for: settings), twoWayFallback: fallbackConfig(for: settings), replay: pick.audio)
        guard let markers else { return }
        var slicer = UtteranceSlicer(openMarker: markers.open, myLanguage: myLanguage, expectsTranslation: true)
        slicer.released(closeMarker: markers.close)
        self.slicer = slicer
        holdMarkers = (markers.open, markers.close)
        presynthesized = []
        releasedAt = .now
        talk = .preparing
        engine.prepare(language: language)
        armTimeout(replayTimeout)
    }

    private func reconfigureTwoWay() {
        guard let settings = currentSettings() else { return }
        captioner.reconfigure(config(for: settings), twoWayFallback: fallbackConfig(for: settings))
        engine.prepare(language: theirLanguage)
    }

    private func twoWayRefused(_ message: String) {
        let language = theirLanguage
        // For this session only: the setting stays (caption mode can use it one-way).
        unsupported.insert(language)
        if detectedTheirLanguage == language { detectedTheirLanguage = nil }
        appliedTheirLanguage = theirLanguage
        var detector = TheirLanguageDetector(myLanguage: myLanguage)
        detector.supported.subtract(unsupported)
        self.detector = detector
        abandonUtterance()
        notice = String(localized: "CatchLine can’t translate between \(Language(code: myLanguage).name) and \(Language(code: language).name) in both directions yet. Showing one-way captions.")
    }

    /// Settings as they are now (languages and keywords) for a new config.
    private func currentSettings() -> CaptionSettings? {
        guard captioner.isRunning else { return nil }
        return CaptionSettings(
            sourceLang: defaults.string(forKey: Prefs.sourceLang) ?? Language.auto,
            targetLang: myLanguage,
            terms: defaults.string(forKey: Prefs.terms) ?? "",
            background: defaults.string(forKey: Prefs.background) ?? ""
        )
    }

    // MARK: - Speaking (F2F-05/07)

    /// The sentence a row's replay button / double tap stands for: the whole
    /// spoken sentence for rows the user said while holding, otherwise the
    /// row's own translation. Only the user's own rows have one.
    func sentence(for row: CaptionRow) -> Sentence? {
        if let sentence = sentencesByRow[row.id] { return sentence }
        guard theirLanguage != Language.auto, row.sourceLanguage == myLanguage, !row.target.isEmpty else { return nil }
        return Sentence(id: "row-\(row.id)", text: row.target, language: theirLanguage)
    }

    /// The speaker button (rows and full screen, F2F-05): stops the sentence
    /// if it's the one playing (including the automatic playback after
    /// release), otherwise stops whatever plays and plays this one.
    func toggle(_ sentence: Sentence) {
        if player.playingKey == sentence.id {
            if sentence.id == currentSentence, talk == .preparing || talk == .speaking {
                soundWatchdog?.cancel()
                talk = .idle // stopped on purpose, not a failure
            }
            player.stop() // the microphone unmutes after the usual tail
        } else {
            replay(sentence)
        }
    }

    func isPlaying(_ sentence: Sentence) -> Bool {
        player.playingKey == sentence.id
    }

    func replay(_ sentence: Sentence) {
        notice = nil
        releasedAt = nil
        if talk == .preparing || talk == .speaking {
            // Playing something else replaces the sentence on its way.
            timeout?.cancel()
            soundWatchdog?.cancel()
            slicer = nil
            presynthesized = []
            captioner.transcript.endHold()
            talk = .idle
        }
        if let audio = cache[cacheKey(sentence)] {
            #if DEBUG
            SelfTest.mark("speech.requested", ["text": sentence.text, "lang": sentence.language, "cached": true])
            #endif
            startPlayback(sentence.id, Self.stream(audio))
        } else {
            play(sentence, segments: [engine.synthesize(sentence.text, language: sentence.language)])
        }
    }

    func stopSpeaking() {
        player.stop()
    }

    private func play(_ sentence: Sentence, segments: [AsyncThrowingStream<Data, Error>]) {
        #if DEBUG
        SelfTest.mark("speech.requested", ["text": sentence.text, "lang": sentence.language, "auto": talk == .preparing])
        #endif
        currentSentence = sentence.id
        let key = cacheKey(sentence)
        let joined = AsyncThrowingStream<Data, Error> { continuation in
            let work = Task { @MainActor [weak self] in
                var all = Data()
                var failure: Error?
                for segment in segments {
                    // A failed piece doesn't take the rest of the sentence with it.
                    do {
                        for try await chunk in segment {
                            all.append(chunk)
                            continuation.yield(chunk)
                        }
                    } catch {
                        failure = error
                    }
                    if Task.isCancelled { return continuation.finish() }
                }
                if all.isEmpty, let failure { return continuation.finish(throwing: failure) }
                // Synthesized once: replays are instant and cost nothing (F2F-05).
                if !all.isEmpty, failure == nil { self?.cache[key] = all }
                continuation.finish()
            }
            continuation.onTermination = { _ in work.cancel() }
        }
        startPlayback(sentence.id, joined)
        if talk == .preparing { armSoundWatchdog(for: sentence.id) }
    }

    /// Release → sound must never hang (see `firstSoundTimeout`).
    private func armSoundWatchdog(for id: String) {
        soundWatchdog?.cancel()
        let limit = firstSoundTimeout
        soundWatchdog = Task { [weak self] in
            try? await Task.sleep(for: limit)
            guard !Task.isCancelled, let self, self.talk == .preparing, self.currentSentence == id else { return }
            print("[f2f] no sound \(limit) after the sentence was ready: giving up on it")
            self.talk = .idle
            self.player.stop()
            self.notice = String(localized: "Couldn’t say it aloud. Tap the speaker next to the sentence to try again.")
        }
    }

    private func cacheKey(_ sentence: Sentence) -> String { "\(sentence.language)|\(sentence.text)" }

    private static func stream(_ audio: Data) -> AsyncThrowingStream<Data, Error> {
        AsyncThrowingStream { continuation in
            let chunk = Int(SpeechAudioFormat.sampleRate / 5) * 2 // 200 ms
            var offset = 0
            while offset < audio.count {
                let end = min(offset + chunk, audio.count)
                continuation.yield(audio.subdata(in: offset..<end))
                offset = end
            }
            continuation.finish()
        }
    }

    private func firstSound(_ key: String) {
        #if DEBUG
        SelfTest.mark("speech.first_sound", ["sinceRelease_ms": releasedAt.map { (Date.now.timeIntervalSince($0) * 1000).rounded() } as Any])
        #endif
        if key == currentSentence { soundWatchdog?.cancel() }
        if talk == .preparing, key == currentSentence { talk = .speaking }
        if let releasedAt, key == currentSentence {
            lastLatency = Date.now.timeIntervalSince(releasedAt)
            lastEngine = (engine as? FallbackSpeechEngine)?.lastUsed ?? engine.kind
            print(String(format: "[f2f] release → first sound: %.0f ms (%@)", lastLatency! * 1000, lastEngine?.rawValue ?? "?"))
            self.releasedAt = nil
        }
    }

    /// The phone's own voice must not be captioned as the other person (F2F-07).
    private func playingChanged(_ playing: Bool) {
        #if DEBUG
        SelfTest.mark(playing ? "speech.start" : "speech.end")
        #endif
        unmute?.cancel()
        if playing {
            captioner.micMuted = true
        } else {
            if !switchingPlayback {
                if talk == .preparing {
                    // Ended without a sound (the voice failed): say so, free the bar.
                    soundWatchdog?.cancel()
                    notice = String(localized: "Couldn’t say it aloud. Tap the speaker next to the sentence to try again.")
                    talk = .idle
                } else if talk == .speaking {
                    talk = .idle
                }
            }
            unmute = Task { [weak self] in
                try? await Task.sleep(for: Self.muteTail)
                guard !Task.isCancelled else { return }
                self?.captioner.micMuted = false
            }
            // Switching sentences also passes through "not playing": decide
            // once that has settled.
            let finished = playbackKey
            Task { @MainActor [weak self] in self?.sentenceFinished(finished) }
        }
    }

    private func startPlayback(_ key: String, _ audio: AsyncThrowingStream<Data, Error>) {
        tipRowID = nil // never alongside audio
        playbackKey = key
        switchingPlayback = true
        player.play(key: key, audio: audio)
        switchingPlayback = false
    }

    // MARK: - Full-screen tip (F2F-06)

    /// Opens the full-screen view (button or double tap); the tip is done for good.
    func showFullScreen(_ sentence: Sentence?) {
        fullScreen = sentence
        guard sentence != nil else { return }
        tipRule.fullScreenOpened()
        tipRowID = nil
        saveTip()
    }

    func closeFullScreen() {
        fullScreen = nil
    }

    func dismissTip() {
        tipRule.dismissed()
        tipRowID = nil
        saveTip()
    }

    #if DEBUG
    /// Settings (Debug): show the mode chooser card and the full-screen tip again.
    func resetTips() {
        tipRule = FullScreenTipRule(displays: 0, finished: false)
        tipRowID = nil
        saveTip()
        defaults.set(false, forKey: Prefs.modeChooserShown)
    }
    #endif

    private func sentenceFinished(_ key: String?) {
        let row = key.flatMap(row(for:))
        let moment = FullScreenTipRule.Moment(
            faceToFace: captioner.isFaceToFace,
            holding: gesture.isPressed || talk == .holding || talk == .cancelArmed,
            playing: player.isPlaying,
            chooserVisible: chooserVisible,
            ownSentence: row != nil
        )
        guard tipRule.sentenceFinished(moment) else { return }
        #if DEBUG
        SelfTest.mark("ui.tip", ["displays": tipRule.displays])
        #endif
        tipRowID = row
        saveTip()
    }

    private func row(for key: String) -> Int? {
        if let row = sentencesByRow.first(where: { $0.value.id == key })?.key { return row }
        if key.hasPrefix("row-") { return Int(key.dropFirst(4)) }
        return nil
    }

    private func saveTip() {
        defaults.set(tipRule.displays, forKey: Prefs.fullScreenTipDisplays)
        defaults.set(tipRule.finished, forKey: Prefs.fullScreenTipFinished)
    }

    // MARK: - Engine choice

    /// Which voice to use. Only Debug builds honour the Settings switch: a
    /// choice saved by a Debug build on the same phone must not make a
    /// release build ask the (undeployed) `/api/tts-key` for every sentence.
    nonisolated static func engineKind(choice: String?, debugBuild: Bool) -> SpeechEngineKind {
        guard debugBuild, let choice, let kind = SpeechEngineKind(rawValue: choice) else { return AppConfig.defaultSpeechEngine }
        return kind
    }

    private var engine: SpeechEngine {
        if let engineOverride { return engineOverride }
        let kind = Self.engineKind(choice: defaults.string(forKey: Prefs.speechEngine), debugBuild: AppConfig.isDebugBuild)
        if let engine = engines[kind] { return engine }
        let system = engines[.system] ?? SystemSpeechEngine()
        engines[.system] = system
        let made: SpeechEngine
        switch kind {
        case .system:
            made = system
        case .soniox:
            let api = api
            made = FallbackSpeechEngine(
                primary: SonioxSpeechEngine(fetchKey: {
                    guard let api else { throw SpeechError(message: "No backend") }
                    return try await api.ttsKey()
                }),
                backup: system
            )
        }
        engines[kind] = made
        return made
    }
}
