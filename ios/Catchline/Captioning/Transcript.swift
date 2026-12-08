import Foundation
import Observation

/// One token from a Soniox real-time result.
nonisolated struct SonioxToken: Decodable, Equatable, Sendable {
    let text: String
    let isFinal: Bool
    let translationStatus: String?
    /// Detected language of a spoken token (with language identification on);
    /// for a translation token, the language it was translated into.
    var language: String? = nil
    /// Translation tokens: the language of the speech that was translated.
    var sourceLanguage: String? = nil

    enum CodingKeys: String, CodingKey {
        case text, language
        case isFinal = "is_final"
        case translationStatus = "translation_status"
        case sourceLanguage = "source_language"
    }

    /// Soniox's marker for "everything up to a `finalize` request is final".
    var isFinalizeMarker: Bool { text == "<fin>" }

    var isTranslation: Bool { translationStatus == "translation" }
    /// Spoken in the target language already, so Soniox won't translate it.
    var isUntranslated: Bool { translationStatus == "none" }
    /// Speech whose translation will follow (`original`). Speech already in
    /// the target language (`none`) and captions-only sessions (no status)
    /// get no translation.
    var willBeTranslated: Bool { translationStatus == "original" }
}

/// One caption block: a chunk of recognized speech plus its translation.
///
/// Soniox finalizes source text in sentence-ish chunks and streams the
/// translation of each chunk right after it, so a row is "source chunk(s) →
/// translation". A new row starts when source text to translate arrives after
/// the current row already received translation, or after an endpoint (`<end>`).
///
/// Speech already in the target language ("Hi hello 小朋友" → zh) comes back
/// marked `none` and is never translated, so it's kept as-is in the
/// translation line, in spoken order: "你好你好，小朋友".
struct CaptionRow: Identifiable, Equatable {
    /// A run of source speech, as it shows up in the translation line.
    struct Segment: Equatable {
        /// True for speech to be translated: `text` is its translation so far.
        /// False for speech already in the target language: `text` is the speech.
        var translated: Bool
        var text: String
        /// No more translation goes here (a later segment has started receiving it).
        var done = false
    }

    let id: Int
    /// When the row's first word was finalized.
    let at: Date
    var source: String
    var segments: [Segment] = []
    var closed: Bool
    /// Whether any translation arrived (the next source text starts a new row).
    var hasTranslation = false
    /// Characters of finalized speech per detected language.
    var spokenLanguages: [String: Int] = [:]

    /// Whether this row's speech gets translated — known from its first word
    /// and never changes, so the row never swaps its big and small lines.
    var expectsTranslation: Bool { segments.contains(where: \.translated) }

    /// The language most of this row was spoken in, if identified.
    var sourceLanguage: String? {
        spokenLanguages.max { $0.value == $1.value ? $0.key > $1.key : $0.value < $1.value }?.key
    }

    /// The translation line. Empty when nothing needs translating (it would
    /// just repeat the source). Stops before a segment whose translation
    /// hasn't arrived yet, so the line only ever grows at the end.
    var target: String {
        guard segments.contains(where: \.translated) else { return "" }
        var out = ""
        for segment in segments {
            if segment.translated, segment.text.isEmpty, !closed { break }
            out += segment.text
        }
        return String(out.drop(while: \.isWhitespace))
    }
}

@Observable
final class Transcript {
    private(set) var rows: [CaptionRow] = []
    /// Non-final source text still being recognized (shown dimmed).
    private(set) var liveSource = ""
    /// Non-final translation text, if the server sends any.
    private(set) var liveTarget = ""
    /// The live (non-final) speech will be translated: its tokens are
    /// `original`, so it shows as "…" (translation to come) over the speech.
    private(set) var liveTranslated = false
    private var nextID = 1
    /// Characters of finalized speech per detected language, counting only
    /// speech that gets translated (i.e. not already in the target language).
    @ObservationIgnored private var spokenCharacters: [String: Int] = [:]

    var isEmpty: Bool { rows.isEmpty }

    /// Apply one result message. Non-final tokens replace the previous ones.
    func apply(_ tokens: [SonioxToken], now: Date = .now) {
        var source = ""
        var target = ""
        var translatedLive = false
        for token in tokens {
            switch token.text {
            case "<end>":
                // Never splits the held row: one hold is one row (F2F-04).
                closeLastRow()
                continue
            case "<fin>":
                continue
            default:
                break
            }
            if !token.isFinal {
                if token.isTranslation {
                    target += token.text
                } else {
                    source += token.text
                    if token.willBeTranslated { translatedLive = true }
                }
            } else if token.isTranslation {
                appendTarget(token.text, held: isHeld(translation: token), now: now)
            } else {
                let i = appendSource(token.text, untranslated: !token.willBeTranslated, held: isHeld(spoken: token), now: now)
                if let language = token.language {
                    rows[i].spokenLanguages[language, default: 0] += token.text.count
                }
                if !token.isUntranslated, let language = token.language {
                    spokenCharacters[language, default: 0] += token.text.count
                }
            }
        }
        sealFilledSegments()
        if liveSource != source { liveSource = source }
        if liveTarget != target { liveTarget = target }
        let live = translatedLive || !target.isEmpty
        if liveTranslated != live { liveTranslated = live }
    }

    /// Whether the live text, once final, starts a row of its own (the same
    /// decision `appendSource` makes), so it's shown apart rather than inside
    /// the last row.
    var liveStartsNewRow: Bool {
        guard let j = openIndex else { return true }
        return startsNewRow(after: rows[j], untranslated: !liveTranslated)
    }

    /// The rows a translation can still arrive for: translation goes to the
    /// newest row (`appendTarget`), or to the held row while a hold lasts.
    /// Any other row without translation won't get one any more.
    var rowsAwaitingTranslation: Set<Int> {
        Set([openIndex, holdIndex].compactMap { $0 }.map { rows[$0].id })
    }

    /// A new Soniox stream started: in-flight non-final text is gone with
    /// the old one, and the next words must not glue onto the old row.
    func sessionRestarted() {
        guard !liveSource.isEmpty || !liveTarget.isEmpty else { return }
        liveSource = ""
        liveTarget = ""
        liveTranslated = false
        closeLastRow()
    }

    /// Keep whatever non-final text is left when the session ends for good.
    func commitLive(now: Date = .now) {
        guard !liveSource.isEmpty || !liveTarget.isEmpty else { return }
        if !liveSource.isEmpty { appendSource(liveSource, untranslated: !liveTranslated, held: false, now: now) }
        if !liveTarget.isEmpty { appendTarget(liveTarget, held: false, now: now) }
        liveSource = ""
        liveTarget = ""
        liveTranslated = false
        closeLastRow()
    }

    /// The language most of the translated speech was in, if it clearly
    /// dominated (≥ 80%) a reasonably long session.
    func dominantSpokenLanguage(minCharacters: Int = 60) -> String? {
        let total = spokenCharacters.values.reduce(0, +)
        guard total >= minCharacters, let top = spokenCharacters.max(by: { $0.value < $1.value }),
              Double(top.value) >= Double(total) * 0.8 else { return nil }
        return top.key
    }

    /// Face-to-face: drops rows that are about to be captioned again (the user's
    /// words, replayed into a new two-way stream once their language is known).
    func removeRows(_ ids: Set<Int>) {
        guard !ids.isEmpty else { return }
        rows.removeAll { ids.contains($0.id) }
        closeLastRow() // the next words start a row of their own
    }

    func reset() {
        spokenCharacters = [:]
        rows = []
        liveSource = ""
        liveTarget = ""
        liveTranslated = false
        hold = nil
    }

    // MARK: - Face to face: one hold, one row

    /// While the talk bar is held, everything the user says in their own
    /// language (and its translation) goes into one row, whatever endpoints
    /// Soniox finds inside it. The other person's words keep their own rows.
    private struct Hold {
        let language: String
        var rowID: Int?
        /// False once the window closed: only late translation still comes in.
        var acceptsSpeech = true
    }

    private var hold: Hold?

    /// The row collecting the current (or just released) hold, once it has words.
    var holdRowID: Int? { hold?.rowID }

    /// The window's opening marker came back: start collecting.
    func beginHold(language: String) {
        endHold()
        hold = Hold(language: language)
    }

    /// The window's closing marker came back: no more speech joins the row.
    func stopHoldSpeech() {
        hold?.acceptsSpeech = false
    }

    /// The held sentence is complete (or abandoned): close its row.
    func endHold() {
        if let id = hold?.rowID, let i = rows.firstIndex(where: { $0.id == id }) { rows[i].closed = true }
        hold = nil
    }

    private func isHeld(spoken token: SonioxToken) -> Bool {
        guard let hold, hold.acceptsSpeech else { return false }
        return token.language == hold.language || token.isUntranslated
    }

    private func isHeld(translation token: SonioxToken) -> Bool {
        guard let hold else { return false }
        if let source = token.sourceLanguage { return source == hold.language }
        return token.language != nil && token.language != hold.language
    }

    private var holdIndex: Int? {
        guard let id = hold?.rowID else { return nil }
        return rows.lastIndex { $0.id == id }
    }

    /// The last row outside the hold (with no hold: simply the last row).
    private var openIndex: Int? {
        guard let id = hold?.rowID else { return rows.indices.last }
        return rows.lastIndex { $0.id != id }
    }

    private func newRow(_ source: String, now: Date) -> Int {
        rows.append(CaptionRow(id: nextID, at: now, source: source, closed: false))
        nextID += 1
        return rows.count - 1
    }

    @discardableResult
    private func appendSource(_ text: String, untranslated: Bool, held: Bool, now: Date) -> Int {
        let i: Int
        if held {
            if let h = holdIndex {
                i = h
                rows[i].source += rows[i].source.isEmpty ? text.trimmingLeadingWhitespace() : text
            } else {
                i = newRow(text.trimmingLeadingWhitespace(), now: now)
                hold?.rowID = rows[i].id
            }
        } else if let j = openIndex, !startsNewRow(after: rows[j], untranslated: untranslated) {
            // Speech that won't be translated can't break source → translation
            // pairing, so it stays with the sentence it followed ("Hi hello 小朋友").
            i = j
            rows[i].source += text
        } else {
            i = newRow(text.trimmingLeadingWhitespace(), now: now)
        }
        if let last = rows[i].segments.last, last.translated == !untranslated {
            // Same kind as the previous run: grow it (passthrough keeps the words).
            if untranslated { rows[i].segments[rows[i].segments.count - 1].text += text }
        } else {
            rows[i].segments.append(.init(translated: !untranslated, text: untranslated ? text : ""))
        }
        return i
    }

    /// A new row starts after a closed row; for speech to translate after a
    /// row that already got translation; and for speech to translate after a
    /// row that so far is only speech needing none (e.g. my own language) —
    /// so a row's kind (translated or not) is fixed by its first word.
    private func startsNewRow(after row: CaptionRow, untranslated: Bool) -> Bool {
        row.closed
            || (row.hasTranslation && !untranslated)
            || (!untranslated && !row.segments.isEmpty && !row.expectsTranslation)
    }

    private func appendTarget(_ text: String, held: Bool, now: Date) {
        let i: Int
        if held {
            if let h = holdIndex {
                i = h
            } else {
                i = newRow("", now: now)
                hold?.rowID = rows[i].id
            }
        } else {
            i = openIndex ?? newRow("", now: now)
        }
        rows[i].hasTranslation = true
        // Translation fills the earliest translatable segment still open.
        if let j = rows[i].segments.firstIndex(where: { $0.translated && !$0.done }) {
            rows[i].segments[j].text += text
        } else {
            rows[i].segments.append(.init(translated: true, text: text))
        }
    }

    /// Soniox sends each chunk's translation together, so at the end of a
    /// message a segment that got translation is complete — if a later
    /// segment is waiting for its own. (Otherwise more of it may follow.)
    private func sealFilledSegments() {
        for i in Set([openIndex, holdIndex].compactMap { $0 }) {
            let segments = rows[i].segments
            for j in segments.indices where segments[j].translated && !segments[j].done && !segments[j].text.isEmpty {
                if segments[(j + 1)...].contains(where: \.translated) { rows[i].segments[j].done = true }
            }
        }
    }

    /// Closes the newest row outside the hold.
    private func closeLastRow() {
        if let i = openIndex, !rows[i].closed { rows[i].closed = true }
    }
}

extension Transcript {
    func exportText(startedAt: Date, sourceLang: String, targetLang: String) -> String {
        let header = "CatchLine transcript — \(startedAt.formatted(.dateTime.year().month(.twoDigits).day(.twoDigits).hour(.twoDigits(amPM: .omitted)).minute(.twoDigits))) (\(sourceLang) → \(targetLang))"
        let body = rows
            .filter { !$0.source.isEmpty || !$0.target.isEmpty }
            .map { row -> String in
                let stamp = "[\(formatElapsed(row.at.timeIntervalSince(startedAt)))]"
                let indent = String(repeating: " ", count: stamp.count + 1)
                return row.target.isEmpty ? "\(stamp) \(row.source)" : "\(stamp) \(row.source)\n\(indent)\(row.target)"
            }
        return ([header, ""] + body + [""]).joined(separator: "\n")
    }
}

func formatElapsed(_ seconds: TimeInterval) -> String {
    let total = max(0, Int(seconds))
    return String(format: "%02d:%02d:%02d", total / 3600, (total % 3600) / 60, total % 60)
}

private extension String {
    func trimmingLeadingWhitespace() -> String {
        String(drop(while: \.isWhitespace))
    }
}
