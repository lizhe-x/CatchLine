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

    var myLanguage: String { defaults.string(forKey: Prefs.targetLang) ?? Language.systemTarget }
    var theirLanguage: String { defaults.string(forKey: Prefs.theirLang) ?? Language.auto }
    var recentTheirLanguages: String { defaults.string(forKey: Prefs.recentTheirLangs) ?? "" }

    func config(for settings: CaptionSettings) -> SonioxConfig {
        settings.faceToFaceConfig(theirs: theirLanguage, recent: RecentLanguages.decode(recentTheirLanguages))
    }

    func fallbackConfig(for settings: CaptionSettings) -> SonioxConfig {
        settings.faceToFaceConfig(theirs: Language.auto, recent: RecentLanguages.decode(recentTheirLanguages))
    }

    /// The chip "Them: Spanish" / "Them: Auto" (F2F-02).
    func setTheirLanguage(_ code: String, settings: CaptionSettings) {
        // Whatever was held, waiting or playing belongs to the old language.
        let waiting = pendingPick
        abandonUtterance()
        remember(code)
        // Load the voice as soon as the language is known (also when not listening yet).
        if code != Language.auto { engine.prepare(language: code) }
        if let waiting, code != Language.auto, captioner.isRunning, captioner.isFaceToFace {
            // Words spoken while the language was unknown: say them in the new one.
            pendingPick = nil
            detector = nil
            translateAgain(waiting, into: code)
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

    func start(settings: CaptionSettings) async {
        resetSession()
        await captioner.start(config: config(for: settings), faceToFace: true, twoWayFallback: fallbackConfig(for: settings))
        if captioner.isRunning { sessionStarted() }
    }

    /// Captions ↔ face to face while listening (F2F-01: one tap, no restart).
    func switchMode(to mode: CaptionMode, settings: CaptionSettings) {
        guard captioner.isRunning else { return }
        resetSession()
        if mode == .faceToFace {
            captioner.switchMode(faceToFace: true, config: config(for: settings), twoWayFallback: fallbackConfig(for: settings))
            sessionStarted()
        } else {
            captioner.switchMode(faceToFace: false, config: settings.sonioxConfig(), twoWayFallback: nil)
        }
    }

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
    }

    private func sessionStarted() {
        detector = theirLanguage == Language.auto ? TheirLanguageDetector(myLanguage: myLanguage) : nil
        if theirLanguage != Language.auto { engine.prepare(language: theirLanguage) }
    }

    private func sessionLanguageChanged(settings: CaptionSettings) {
        guard captioner.isRunning, captioner.isFaceToFace else { return }
        detector = theirLanguage == Language.auto ? TheirLanguageDetector(myLanguage: myLanguage) : nil
        captioner.reconfigure(config(for: settings), twoWayFallback: fallbackConfig(for: settings))
        // Load the voice now, so the first sentence in this language isn't slow.
        if theirLanguage != Language.auto { engine.prepare(language: theirLanguage) }
    }

    private func remember(_ code: String) {
        defaults.set(code, forKey: Prefs.theirLang)
        if code != Language.auto {
            defaults.set(RecentLanguages.adding(code, to: recentTheirLanguages), forKey: Prefs.recentTheirLangs)
        }
    }

    // MARK: - Talk bar (F2F-04)

    /// Finger down. Only cheap, order-critical work happens here; the talk
    /// bar has already shown the press and played the haptic itself, and
    /// anything slower (stopping playback, warming the voice) runs right after.
    func press() {
        guard captioner.isFaceToFace, captioner.isRunning, !gesture.isPressed else { return }
        gesture.press(at: .now)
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

    func release(inside: Bool) {
        guard gesture.isPressed else { return }
        let outcome = gesture.release(at: .now, inside: inside)
        let close = captioner.releaseToTalk()
        if let close, let open = holdMarkers?.open { holdMarkers = (open, close) }
        guard outcome == .speak, let close, slicer != nil else {
            slicer = nil
            presynthesized = []
            talk = .idle
            return
        }
        slicer?.released(closeMarker: close)
        releasedAt = .now
        talk = .preparing
        armTimeout(releaseTimeout)
        finishIfComplete()
    }

    // MARK: - Stream events

    private func handle(_ event: Captioner.StreamEvent) {
        switch event {
        case let .tokens(tokens):
            if let language = detector?.observe(tokens) {
                detector = nil
                theirLanguageFound(language)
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
            notice = String(localized: "Didn’t catch that. Hold the bar and speak again.")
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

    private func theirLanguageFound(_ language: String) {
        guard theirLanguage == Language.auto, !unsupported.contains(language) else { return }
        print("[f2f] their language:", language)
        remember(language)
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
        remember(language)
        detector = nil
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
        unsupported.insert(language)
        defaults.set(Language.auto, forKey: Prefs.theirLang)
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
            startPlayback(sentence.id, Self.stream(audio))
        } else {
            play(sentence, segments: [engine.synthesize(sentence.text, language: sentence.language)])
        }
    }

    func stopSpeaking() {
        player.stop()
    }

    private func play(_ sentence: Sentence, segments: [AsyncThrowingStream<Data, Error>]) {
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
    /// Settings (Debug): show the face-to-face hint and full-screen tip again.
    func resetTips() {
        tipRule = FullScreenTipRule(displays: 0, finished: false)
        tipRowID = nil
        saveTip()
        defaults.set(false, forKey: Prefs.faceToFaceHintShown)
    }
    #endif

    private func sentenceFinished(_ key: String?) {
        let row = key.flatMap(row(for:))
        let moment = FullScreenTipRule.Moment(
            faceToFace: captioner.isFaceToFace,
            holding: gesture.isPressed || talk == .holding || talk == .cancelArmed,
            playing: player.isPlaying,
            hintVisible: !defaults.bool(forKey: Prefs.faceToFaceHintShown),
            ownSentence: row != nil
        )
        guard tipRule.sentenceFinished(moment) else { return }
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
