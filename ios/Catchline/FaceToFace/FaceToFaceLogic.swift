import Foundation

// Face-to-face (面对面) mode: the decisions that don't need a device, kept
// free of audio and UI so the unit tests can drive them directly.
// Spec: docs/face-to-face/requirements.md (F2F-01 … F2F-07).

/// Which screen the caption page shows. Remembered between launches.
enum CaptionMode: String, CaseIterable, Identifiable {
    case captions
    case faceToFace
    var id: String { rawValue }
}

/// What each mode is for, in the user's words (2026-12-07): the one-time
/// chooser card's rows and each mode's empty state say the same thing.
struct ModeIntro: Equatable {
    var mode: CaptionMode
    var icon: String
    /// The mode's name as on the switch at the top.
    var name: String
    var title: String
    var body: String

    static func of(_ mode: CaptionMode) -> ModeIntro {
        switch mode {
        case .captions:
            .init(mode: mode, icon: "captions.bubble.fill", name: String(localized: "Captions"),
                  title: String(localized: "Listen to others"),
                  body: String(localized: "Meetings, classes, videos, calls. Shows captions and translation only; the phone stays silent."))
        case .faceToFace:
            .init(mode: mode, icon: "person.2.wave.2.fill", name: String(localized: "Face to Face"),
                  title: String(localized: "Talk with someone in front of you"),
                  body: String(localized: "You each speak your own language. Hold to speak, and the phone reads it aloud to them."))
        }
    }

    /// The empty caption area: what the mode is for, then how to start.
    static func howToStart(_ mode: CaptionMode, listening: Bool) -> String {
        switch (mode, listening) {
        case (.captions, false): String(localized: "Tap Start to begin listening.")
        case (.captions, true): String(localized: "Listening… start talking")
        case (.faceToFace, false): String(localized: "Hold the bar below and speak, or tap it to start listening.")
        case (.faceToFace, true): String(localized: "Hold the bar while you speak to have it read aloud. Their replies appear here.")
        }
    }
}

/// The one-time "what do you want to do?" card (2026-12-07): once per
/// install — for a new user right after the language onboarding, for an
/// upgrading user on the first launch of a version that has it (both have
/// never seen it: the flag is new). Never while listening, never over the
/// paywall, the China consent alert, another sheet, or the full-screen tip.
struct ModeChooserRule {
    struct Moment {
        var onboarded: Bool
        var alreadyShown: Bool
        var listening: Bool
        var paywall: Bool
        var consentAlert: Bool
        var otherSheet: Bool
        var tipVisible: Bool
    }

    static func shouldShow(_ m: Moment) -> Bool {
        m.onboarded && !m.alreadyShown && !m.listening && !m.paywall && !m.consentAlert && !m.otherSheet && !m.tipVisible
    }
}

// MARK: - Audio path

/// What goes to Soniox, in order: audio, and `finalize` requests that mark
/// the start and end of a hold-to-talk window (`id` ties the `<fin>` back).
nonisolated enum Outgoing: Equatable, Sendable {
    case audio(Data)
    case finalize(id: Int)

    var audioBytes: Int {
        if case let .audio(data) = self { data.count } else { 0 }
    }
}

/// The face-to-face audio path between the microphone and the stream.
///
/// - Mutes: while the phone is speaking, chunks become silence (F2F-07), so
///   its own voice isn't captioned. Silence rather than nothing keeps the
///   stream's clock running.
/// - Holds back the newest `holdbackBytes` (~0.3 s) of audio, so a press can
///   place its `finalize` slightly in the past: words started just before the
///   finger landed still count (F2F-04 pre-roll). Captions lag by the same.
/// - On release, flushes, lets `trailingBytes` more through (the end of the
///   last word; Soniox advises ~200 ms of silence before finalizing), then
///   places the closing `finalize`.
/// - Keeps a copy of everything between the two markers, so the window can
///   be sent again once the other person's language is known (F2F-02).
///
/// Caption mode uses `holdbackBytes = 0`: every chunk passes straight through.
struct HoldbackLine {
    /// 16 kHz mono Int16: 32 bytes per millisecond.
    static let bytesPerSecond = Int(StreamAudioFormat.sampleRate) * 2
    static let faceToFaceHoldback = bytesPerSecond * 3 / 10
    static let faceToFaceTrailing = bytesPerSecond * 2 / 10

    var holdbackBytes: Int
    var trailingBytes: Int
    /// The phone is speaking: microphone audio is replaced with silence.
    var muted = false

    private var held: [Data] = []
    private var heldBytes = 0
    /// Release in progress: pass through this many more bytes, then finalize.
    private var closing: (id: Int, remaining: Int)?
    private(set) var isRecordingWindow = false
    private var window: [Data] = []

    init(holdbackBytes: Int = 0, trailingBytes: Int = 0) {
        self.holdbackBytes = holdbackBytes
        self.trailingBytes = trailingBytes
    }

    /// One microphone chunk in; whatever is now due to go out.
    mutating func push(_ chunk: Data) -> [Outgoing] {
        let chunk = muted ? Data(count: chunk.count) : chunk
        var out: [Outgoing] = []
        if var closing {
            emit(.audio(chunk), into: &out)
            closing.remaining -= chunk.count
            if closing.remaining <= 0 {
                emit(.finalize(id: closing.id), into: &out)
                self.closing = nil
            } else {
                self.closing = closing
            }
            return out
        }
        held.append(chunk)
        heldBytes += chunk.count
        while heldBytes > holdbackBytes, !held.isEmpty {
            let first = held.removeFirst()
            heldBytes -= first.count
            emit(.audio(first), into: &out)
        }
        return out
    }

    /// Press: the marker goes out ahead of the held-back audio, i.e. ~0.3 s
    /// before now. Starts recording the window.
    mutating func open(id: Int) -> [Outgoing] {
        var out: [Outgoing] = []
        if let closing {
            // Pressed again before the previous release finished: close it now.
            out.append(.finalize(id: closing.id))
            self.closing = nil
            isRecordingWindow = false
        }
        window = []
        isRecordingWindow = true
        out.append(.finalize(id: id))
        return out
    }

    /// A hold that starts the session (2026-12-08): the stream's start is the
    /// window's opening, so no `finalize` is sent over the first, still
    /// silent audio (Soniox answered one with a phantom "我。"). Everything
    /// from the first chunk on is in the window.
    mutating func openAtStreamStart() {
        window = []
        isRecordingWindow = true
    }

    /// A tap or a slide-off: nothing to slice, so no closing `finalize`
    /// either. Held audio goes out; the window ends.
    mutating func dropWindow() -> [Outgoing] {
        var out: [Outgoing] = []
        closing = nil
        isRecordingWindow = false
        window = []
        for chunk in held { out.append(.audio(chunk)) }
        held = []
        heldBytes = 0
        return out
    }

    /// Release: everything held goes out now; the closing marker follows
    /// after `trailingBytes` more audio.
    mutating func close(id: Int) -> [Outgoing] {
        var out: [Outgoing] = []
        for chunk in held { emit(.audio(chunk), into: &out) }
        held = []
        heldBytes = 0
        if trailingBytes <= 0 {
            emit(.finalize(id: id), into: &out)
        } else {
            closing = (id, trailingBytes)
        }
        return out
    }

    /// The audio of the last window (pre-roll to trailing audio), once closed.
    mutating func takeWindow() -> [Data] {
        defer { window = [] }
        return isRecordingWindow ? [] : window
    }

    private mutating func emit(_ item: Outgoing, into out: inout [Outgoing]) {
        out.append(item)
        guard isRecordingWindow else { return }
        switch item {
        case let .audio(data): window.append(data)
        case .finalize: isRecordingWindow = false // only the closing marker can come through here
        }
    }
}

// MARK: - The hold window in the token stream

/// Collects what the user said while holding the bar (F2F-04).
///
/// Press and release each send a `finalize`; Soniox answers each with a
/// `<fin>`. Between the two, final translation tokens whose source is the
/// user's language are the sentence to speak. The other person's words in
/// the same window are ignored.
///
/// Measured (zh↔es, 2026-12-06): the window's translation arrives just
/// before the closing `<fin>`, but a translation may trail it, so the
/// window only counts as complete once the user's last words have their
/// translation (or the caller gives up waiting).
struct UtteranceSlicer {
    let openMarker: Int
    private(set) var closeMarker: Int?
    let myLanguage: String
    /// False while the other language is unknown: the stream is one-way into
    /// the user's language, so their own words come back untranslated.
    let expectsTranslation: Bool

    private(set) var started = false
    private(set) var ended = false
    /// Translation of the user's words, in the other person's language.
    private(set) var translation = ""
    /// The user's words as recognized.
    private(set) var original = ""
    /// The last of the user's tokens in the window was speech whose
    /// translation hasn't arrived yet.
    private(set) var awaitingTranslation = false
    /// How much of `translation` has been handed out already (pre-synthesis).
    private var handedOut = 0

    init(openMarker: Int, myLanguage: String, expectsTranslation: Bool) {
        self.openMarker = openMarker
        self.myLanguage = myLanguage
        self.expectsTranslation = expectsTranslation
    }

    mutating func released(closeMarker: Int) {
        self.closeMarker = closeMarker
    }

    mutating func reached(marker: Int) {
        if marker == openMarker { started = true }
        if marker == closeMarker { started = true; ended = true }
    }

    /// Final tokens between markers, in arrival order. Returns whether any of
    /// them were the user's.
    @discardableResult
    mutating func apply(_ tokens: [SonioxToken]) -> Bool {
        guard started else { return false }
        var mine = false
        for token in tokens where token.isFinal && !token.text.hasPrefix("<") {
            if token.isTranslation {
                guard isMine(translation: token) else { continue }
                // Late translation of the window's speech is still the window's.
                guard !ended || awaitingTranslation else { continue }
                translation += token.text
                awaitingTranslation = false
                mine = true
            } else {
                guard !ended, isMine(spoken: token) else { continue }
                original += token.text
                if expectsTranslation && !token.isUntranslated { awaitingTranslation = true }
                mine = true
            }
        }
        return mine
    }

    /// Closing marker seen and nothing still on its way.
    var isComplete: Bool { ended && !awaitingTranslation }

    var hasSpeech: Bool {
        !original.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            || !translation.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    /// While still holding: translated text that ends a sentence and can be
    /// synthesized already (F2F-07 "start synthesizing early").
    mutating func takeFinishedSentences() -> String? {
        guard !awaitingTranslation else { return nil }
        let pending = translation.dropFirst(handedOut)
        guard let end = pending.lastIndex(where: { Self.sentenceEnds.contains($0) }) else { return nil }
        let piece = String(pending[...end])
        guard !piece.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }
        handedOut += piece.count
        return piece
    }

    /// Whatever hasn't been handed out yet.
    mutating func takeRest() -> String? {
        let rest = String(translation.dropFirst(handedOut))
        handedOut = translation.count
        return rest.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty ? nil : rest
    }

    private static let sentenceEnds: Set<Character> = [".", "?", "!", "。", "？", "！", "…", "؟", "।"]

    private func isMine(spoken token: SonioxToken) -> Bool {
        // One-way into my language marks my own words "none" (nothing to translate).
        token.language == myLanguage || token.isUntranslated
    }

    private func isMine(translation token: SonioxToken) -> Bool {
        if let source = token.sourceLanguage { return source == myLanguage }
        // Older responses without source_language: a translation out of my
        // language is one into another language.
        return token.language != nil && token.language != myLanguage
    }
}

// MARK: - The press itself

/// Press / slide / release rules for the talk bar (F2F-04).
struct HoldGesture {
    /// Shorter presses do nothing.
    static let minimumHold: TimeInterval = 0.3

    enum Outcome: Equatable {
        case speak
        /// Under `minimumHold`: an accidental touch.
        case tooShort
        /// Released outside the bar: the user changed their mind.
        case cancelled
    }

    private(set) var pressedAt: Date?
    /// The finger has slid off the bar; releasing now cancels.
    private(set) var isOutside = false

    var isPressed: Bool { pressedAt != nil }

    mutating func press(at date: Date) {
        pressedAt = date
        isOutside = false
    }

    /// Returns true when the inside/outside state changed (for a haptic tick).
    @discardableResult
    mutating func move(inside: Bool) -> Bool {
        guard isPressed, isOutside == inside else { return false }
        isOutside = !inside
        return true
    }

    mutating func release(at date: Date, inside: Bool? = nil) -> Outcome {
        defer { pressedAt = nil; isOutside = false }
        guard let pressedAt else { return .tooShort }
        if let inside { isOutside = !inside }
        if isOutside { return .cancelled }
        return date.timeIntervalSince(pressedAt) < Self.minimumHold ? .tooShort : .speak
    }
}

/// What the talk bar shows and plays, decided on the touch itself — never
/// waiting for the audio logic. The 0.3 s rule (`HoldGesture`) only decides
/// whether anything is spoken; a short press still looks and feels pressed.
struct TalkPad {
    enum Look: Equatable {
        case idle
        case pressed
        /// Finger slid off the bar: releasing now cancels.
        case cancelArmed
    }

    enum Haptic: Equatable {
        /// Finger down: a firm tap, at once.
        case press
        /// Crossed the bar's edge (either way): a light tick.
        case edge
        /// Released on the bar: a softer tap.
        case release
        /// Released off the bar: a warning buzz, clearly not a release.
        case cancel
    }

    private(set) var look: Look = .idle

    mutating func touchDown() -> Haptic {
        look = .pressed
        return .press
    }

    mutating func touchMoved(inside: Bool) -> Haptic? {
        let next: Look = inside ? .pressed : .cancelArmed
        guard look != .idle, next != look else { return nil }
        look = next
        return .edge
    }

    mutating func touchUp(inside: Bool) -> Haptic {
        defer { look = .idle }
        return inside ? .release : .cancel // same rule as HoldGesture: where the finger lifts
    }
}

/// When to show the "Too noisy to hear?" tip on a sentence's full-screen
/// button (F2F-06): at the moment of need — right after one of the user's
/// own sentences finished playing in face to face — never while holding the
/// bar, while audio plays, or alongside the mode chooser card. At most once
/// per app session and `maxDisplays` times ever; never again once the user
/// has opened full screen (button or double tap) or closed the tip.
///
/// Counted here rather than by TipKit: TipKit's `MaxDisplayCount` has been
/// reported to show fewer times than configured, it has no "once per
/// session" rule, and its popover is modal (the first touch on the talk bar
/// would only dismiss it). Presentation is a plain inline callout.
struct FullScreenTipRule {
    static let maxDisplays = 3

    /// Times shown so far (persisted).
    var displays: Int
    /// Used or dismissed: never show again (persisted).
    var finished: Bool
    /// Shown in this app session already (not persisted).
    var shownThisSession = false

    struct Moment {
        var faceToFace: Bool
        var holding: Bool
        var playing: Bool
        /// The one-time mode chooser card is on screen.
        var chooserVisible: Bool
        /// The sentence that just finished is the user's own (has a row with the button).
        var ownSentence: Bool
    }

    /// One of the user's sentences just finished playing. True = show the tip now.
    mutating func sentenceFinished(_ moment: Moment) -> Bool {
        guard moment.faceToFace, moment.ownSentence, !moment.holding, !moment.playing, !moment.chooserVisible,
              !finished, !shownThisSession, displays < Self.maxDisplays else { return false }
        displays += 1
        shownThisSession = true
        return true
    }

    /// Full screen opened, by the button or by double tap.
    mutating func fullScreenOpened() { finished = true }

    /// The tip's close button.
    mutating func dismissed() { finished = true }
}

/// What the talk bar says (F2F-04). The microphone is always on and the
/// user's words are captioned either way; holding only decides what gets
/// SAID aloud on release. So the bar speaks of saying it aloud, with an
/// output icon (megaphone), never "talk" + a microphone.
///
/// Languages where the inserted name would need a declined form or a
/// particle use a colon instead ("Отпустите, чтобы озвучить: испанский"):
/// ru, ko, ar (see t8.py).
struct TalkBarLabel: Equatable {
    var title: String
    var subtitle: String?
    var icon: String

    /// Idle and holding: "say it aloud". Distinct from the rows' speaker
    /// (replay) and from the bar's own speaking state.
    static let sayAloudIcon = "megaphone.fill"
    static let speakingIcon = "waveform"

    /// `theirLanguage`: the name as used in a sentence, nil while Auto/unknown.
    /// `listening`: a session is running. Before it is, the bar itself starts
    /// one (no separate Start): hold = start and speak, tap = just listen.
    /// `connecting`: released, and the session this hold started isn't up yet.
    /// `opening`: held, but the microphone isn't open yet and takes its time.
    static func make(_ state: FaceToFace.TalkState, cancelled: Bool, theirLanguage: String?,
                     listening: Bool = true, connecting: Bool = false, opening: Bool = false) -> TalkBarLabel {
        if cancelled, state == .idle {
            return .init(title: String(localized: "Cancelled"), subtitle: nil, icon: "xmark")
        }
        switch state {
        case .idle where !listening:
            return .init(title: String(localized: "Hold and Speak"), subtitle: String(localized: "or tap to just listen"), icon: sayAloudIcon)
        case .preparing where connecting, .holding where opening:
            return .init(title: String(localized: "Connecting…"), subtitle: nil, icon: speakingIcon)
        case .idle:
            return .init(
                title: String(localized: "Hold and Speak"),
                subtitle: theirLanguage.map { String(localized: "Release to say it aloud in \($0)") } ?? String(localized: "Release to say it aloud"),
                icon: sayAloudIcon
            )
        case .holding:
            return .init(
                title: String(localized: "Listening…"),
                subtitle: theirLanguage.map { String(localized: "Release to say it in \($0)") } ?? String(localized: "Release to say it"),
                icon: sayAloudIcon
            )
        case .cancelArmed:
            return .init(title: String(localized: "Release to Cancel"), subtitle: nil, icon: "xmark")
        case .preparing:
            return .init(title: String(localized: "Preparing…"), subtitle: nil, icon: speakingIcon)
        case .speaking:
            return .init(title: String(localized: "Saying It Aloud…"), subtitle: nil, icon: speakingIcon)
        }
    }
}

/// The header's language pair, one model for both modes (2026-12-07): their
/// language LEFT, mine RIGHT. Caption mode: one-way arrow, a swap button only
/// when swapping does something. Face to face: two-way arrow (not a button),
/// their side reads "Spanish", "Auto · Spanish" (found this session) or "Auto".
struct LanguagePairDisplay: Equatable {
    var theirs: String
    var mine: String
    var arrow: String
    var captionsOnly: Bool
    var canSwap: Bool

    @MainActor
    static func make(mode: CaptionMode, picked: String, mine: String, faceToFaceTheirs: String) -> LanguagePairDisplay {
        let mineName = Language(code: mine).name
        switch mode {
        case .captions:
            let specific = picked != Language.auto
            return .init(
                theirs: specific ? Language(code: picked).name : String(localized: "Auto"),
                mine: mineName, arrow: LanguagePairBar.arrow(.captions),
                captionsOnly: picked == mine, canSwap: specific && picked != mine
            )
        case .faceToFace:
            return .init(theirs: faceToFaceTheirs, mine: mineName, arrow: LanguagePairBar.arrow(.faceToFace),
                         captionsOnly: false, canSwap: false)
        }
    }
}

/// The speaker button toggles (F2F-05): a stop icon while its sentence plays.
enum SpeakerButton {
    static func symbol(playing: Bool) -> String {
        playing ? "stop.fill" : "speaker.wave.2.fill"
    }
}

// MARK: - The other person's language

/// "Them: Auto" — finds the other person's language from what they say
/// (F2F-02), per complete sentence (2026-12-08).
///
/// Why sentences, not the first letters: short first words are unreliable —
/// a synthetic "¿Sí?" came back as English "See?" with zh/en hints
/// (2026-12-06), and a self-test run had the start of a Spanish reply tagged
/// English ("Narrow. Cigar. Rectal."), which used to lock English after 8
/// letters for the whole session.
///
/// Rule:
/// - A sentence is the final speech up to Soniox's endpoint (`<end>`).
/// - It counts when it has at least `minimumWeight` (letters; a CJK, kana or
///   Hangul character counts 3) and one language has ≥ 80 % of it. My own
///   sentences (mostly my language) and unclear ones are ignored.
/// - The first counting sentence locks its language.
/// - Locked, but the next `switchAfter` (2) counting sentences of theirs are
///   in another language: switch to it. Soniox keeps tagging a third
///   language even in a two-way stream (checked live 2026-12-08: Spanish in a
///   zh↔en stream came back `es`, untranslated), so a wrong lock is visible.
///   A sentence in the locked language resets the count; my sentences in
///   between don't.
struct TheirLanguageDetector {
    let myLanguage: String
    var minimumWeight = 12
    var dominance = 0.8
    var switchAfter = 2
    var supported: Set<String> = Set(Language.sonioxCodes)
    /// The language locked so far (nil until the first counting sentence).
    private(set) var detected: String?
    /// The sentence being heard: weight per language.
    private(set) var sentence: [String: Int] = [:]
    /// Consecutive counting sentences in a language other than `detected`.
    private(set) var otherRun: (language: String, count: Int)?

    init(myLanguage: String) {
        self.myLanguage = myLanguage
    }

    /// Feeds tokens in order; returns a language when the session should
    /// lock to it (first time) or switch to it.
    mutating func observe(_ tokens: [SonioxToken]) -> String? {
        var result: String?
        for token in tokens where token.isFinal && !token.isTranslation {
            if token.text == "<end>" {
                if let language = endSentence() { result = language }
                continue
            }
            guard !token.text.hasPrefix("<"), let language = token.language else { continue }
            sentence[language, default: 0] += Self.weight(token.text)
        }
        return result
    }

    private mutating func endSentence() -> String? {
        defer { sentence = [:] }
        let total = sentence.values.reduce(0, +)
        guard let top = sentence.max(by: { $0.value == $1.value ? $0.key > $1.key : $0.value < $1.value }),
              top.value >= minimumWeight, Double(top.value) >= Double(total) * dominance else { return nil }
        let language = top.key
        guard language != myLanguage, supported.contains(language) else { return nil } // mine, or unusable
        guard let current = detected else {
            detected = language
            return language
        }
        if language == current {
            otherRun = nil
            return nil
        }
        let count = otherRun?.language == language ? otherRun!.count + 1 : 1
        otherRun = (language, count)
        guard count >= switchAfter else { return nil }
        detected = language
        otherRun = nil
        return language
    }

    /// Letters count 1; a CJK ideograph, kana or Hangul syllable counts 3
    /// (about a word), so short Chinese or Japanese sentences can count too.
    static func weight(_ text: String) -> Int {
        text.unicodeScalars.reduce(0) { sum, scalar in
            guard CharacterSet.letters.contains(scalar) else { return sum }
            switch scalar.value {
            case 0x3040...0x30FF, 0x3400...0x4DBF, 0x4E00...0x9FFF, 0xAC00...0xD7AF, 0xF900...0xFAFF: return sum + 3
            default: return sum + 1
            }
        }
    }
}

/// Recently used "their" languages, newest first (quick picker, F2F-02).
enum RecentLanguages {
    static let limit = 5

    /// Only real language codes, each once (whatever was stored).
    static func decode(_ stored: String) -> [String] {
        var seen = Set<String>()
        return stored.split(separator: ",")
            .map { $0.trimmingCharacters(in: .whitespaces) }
            .filter { Language.sonioxCodes.contains($0) && seen.insert($0).inserted }
    }

    static func adding(_ code: String, to stored: String) -> String {
        ([code] + decode(stored).filter { $0 != code }).prefix(limit).joined(separator: ",")
    }

    /// Moves `code` to the front of the stored list (Auto isn't a language).
    static func remember(_ code: String, in defaults: UserDefaults = .standard) {
        guard code != Language.auto, Language.sonioxCodes.contains(code) else { return }
        let stored = defaults.string(forKey: Prefs.recentTheirLangs) ?? ""
        defaults.set(adding(code, to: stored), forKey: Prefs.recentTheirLangs)
    }

    /// The short list both language sheets and the quick picker show for
    /// "their language", in one order: recent picks, then the usual guesses
    /// (never my language), up to `count`, plus the current pick if it's
    /// further down. Only real language codes ever become rows: an empty or
    /// unknown `current` (the quick picker has no selection) adds nothing,
    /// so no blank row appears, ticked or not.
    @MainActor
    static func shortList(recent: String, myLanguage: String, current: String, count: Int = 4) -> [String] {
        var codes = Array(quickChoices(recent: recent, myLanguage: myLanguage).prefix(count))
        if Language.sonioxCodes.contains(current), current != myLanguage, !codes.contains(current) { codes.append(current) }
        return codes
    }

    /// Recent languages first, then the usual guesses; never my language.
    @MainActor
    static func quickChoices(recent: String, myLanguage: String) -> [String] {
        var seen: Set<String> = [myLanguage]
        return (decode(recent) + Language.likelySources(target: myLanguage))
            .filter { Language.sonioxCodes.contains($0) && seen.insert($0).inserted }
    }
}

extension CaptionSettings {
    /// Face-to-face stream config: two-way between my language and theirs
    /// once theirs is known; until then (Auto) the same one-way captions as
    /// caption mode, which is also the fallback if the pair is unsupported.
    func faceToFaceConfig(theirs: String, recent: [String] = []) -> SonioxConfig {
        guard theirs != Language.auto, theirs != targetLang else {
            var auto = self
            auto.sourceLang = Language.auto
            var config = auto.sonioxConfig()
            // Bias detection toward languages this user met before.
            var seen = Set<String>()
            config.languageHints = Array((config.languageHints + recent).filter { seen.insert($0).inserted }.prefix(6))
            return config
        }
        var two = self
        two.sourceLang = theirs
        var config = two.sonioxConfig()
        config.languageHints = [targetLang, theirs]
        config.translation = .init(languageA: targetLang, languageB: theirs)
        return config
    }
}

// MARK: - Display

/// Which line of a caption is big — one rule for both modes (2026-12-08):
///
/// 1. Speech that gets translated: the translation is the big line, the
///    original the small grey line below.
/// 2. Nothing to translate (speech already in my language, or captions
///    only): the original is the big line, no small line.
/// 3. No flip: whether a row is translated is known from its first word
///    (even a non-final one: Soniox marks it `original`), so the original
///    never jumps from big to small. Until the translation starts, the big
///    line is a dimmed "…" (`placeholder`) with the original small below.
/// 4. No "…" left behind: the "…" only stands while the translation can
///    still come — listening, and the row is where translation goes (the
///    newest row, or the held row; see `Transcript.rowsAwaitingTranslation`).
///    Otherwise a row that never got its translation shows its original big.
struct CaptionLines: Equatable {
    var big: String
    var bigLive: String
    var small: String
    var smallLive: String
    /// Show a dimmed "…" as the big line (translation on its way).
    var placeholder = false

    init(big: String, bigLive: String, small: String, smallLive: String, placeholder: Bool = false) {
        self.big = big
        // Live text that starts a line drops the token's leading space, so it
        // lines up with the rows below.
        self.bigLive = big.isEmpty ? String(bigLive.drop(while: \.isWhitespace)) : bigLive
        self.small = small
        self.smallLive = small.isEmpty ? String(smallLive.drop(while: \.isWhitespace)) : smallLive
        self.placeholder = placeholder
    }

    /// `translated`: the row's speech gets translated. `awaiting`: its
    /// translation can still arrive (rule 4).
    init(source: String, target: String, liveSource: String, liveTarget: String, translated: Bool, awaiting: Bool) {
        guard translated else {
            self.init(big: source, bigLive: liveSource, small: "", smallLive: "")
            return
        }
        if !target.isEmpty || !liveTarget.isEmpty {
            self.init(big: target, bigLive: liveTarget, small: source, smallLive: liveSource)
        } else if awaiting {
            self.init(big: "", bigLive: "", small: source, smallLive: liveSource, placeholder: true)
        } else {
            // The translation won't come any more: the speech is what there is.
            self.init(big: source, bigLive: liveSource, small: "", smallLive: "")
        }
    }
}
