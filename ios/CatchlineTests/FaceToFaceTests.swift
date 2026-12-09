import AVFoundation
import Foundation
import Testing
@testable import Catchline

// Face-to-face mode (docs/face-to-face/requirements.md): the parts that
// don't need a device or the network.

private func chunk(_ n: Int, ms: Int = 100) -> Data {
    Data(repeating: UInt8(n), count: ms * 32) // 16 kHz Int16: 32 bytes per ms
}

private func spoken(_ text: String, _ language: String, status: String = "original") -> SonioxToken {
    SonioxToken(text: text, isFinal: true, translationStatus: status, language: language)
}

private func translated(_ text: String, into language: String, from source: String) -> SonioxToken {
    SonioxToken(text: text, isFinal: true, translationStatus: "translation", language: language, sourceLanguage: source)
}

private let fin = SonioxToken(text: "<fin>", isFinal: true, translationStatus: "original", language: "zh")

@MainActor
struct HoldbackLineTests {
    @Test func captionModePassesEveryChunkStraightThrough() {
        var line = HoldbackLine()
        #expect(line.push(chunk(1)) == [.audio(chunk(1))])
        #expect(line.push(chunk(2)) == [.audio(chunk(2))])
    }

    /// F2F-04: "按晚了也不丢字：往前多取约 0.3 秒" — the press marker lands
    /// before the newest 0.3 s, so those chunks belong to the window.
    @Test func pressMarkerLandsBeforeTheLast300ms() {
        var line = HoldbackLine(holdbackBytes: HoldbackLine.faceToFaceHoldback, trailingBytes: HoldbackLine.faceToFaceTrailing)
        var out: [Outgoing] = []
        for n in 1...5 { out += line.push(chunk(n)) }
        #expect(out == [.audio(chunk(1)), .audio(chunk(2))]) // 3, 4, 5 held back
        out += line.open(id: 7)
        out += line.push(chunk(6))
        #expect(out == [.audio(chunk(1)), .audio(chunk(2)), .finalize(id: 7), .audio(chunk(3))])
    }

    @Test func releaseFlushesThenFinalizesAfter200msMoreAudio() {
        var line = HoldbackLine(holdbackBytes: HoldbackLine.faceToFaceHoldback, trailingBytes: HoldbackLine.faceToFaceTrailing)
        for n in 1...5 { _ = line.push(chunk(n)) }
        _ = line.open(id: 1)
        _ = line.push(chunk(6))
        #expect(line.close(id: 2) == [.audio(chunk(4)), .audio(chunk(5)), .audio(chunk(6))])
        #expect(line.push(chunk(7)) == [.audio(chunk(7))])
        #expect(line.push(chunk(8)) == [.audio(chunk(8)), .finalize(id: 2)])
        // Afterwards the line holds back again.
        #expect(line.push(chunk(9)) == [])
        // The window: pre-roll (3–5), the hold (6) and the trailing audio (7–8).
        #expect(line.takeWindow() == [chunk(3), chunk(4), chunk(5), chunk(6), chunk(7), chunk(8)])
        #expect(line.takeWindow() == [])
    }

    /// F2F-07: while the phone speaks, the microphone becomes silence.
    @Test func mutedMicrophoneSendsSilence() {
        var line = HoldbackLine()
        line.muted = true
        #expect(line.push(chunk(9)) == [.audio(Data(count: 3200))])
        line.muted = false
        #expect(line.push(chunk(9)) == [.audio(chunk(9))])
    }

    @Test func pressingAgainBeforeTheCloseWentOutClosesItFirst() {
        var line = HoldbackLine(holdbackBytes: 0, trailingBytes: 6400)
        _ = line.open(id: 1)
        _ = line.push(chunk(1))
        _ = line.close(id: 2)
        #expect(line.open(id: 3) == [.finalize(id: 2), .finalize(id: 3)])
    }
}

@MainActor
struct UtteranceSlicerTests {
    /// Replays the token stream the way `Captioner` delivers it: each `<fin>`
    /// becomes the next marker id.
    private func run(_ messages: [[SonioxToken]], slicers: inout [UtteranceSlicer], firstMarker: Int = 1) {
        var marker = firstMarker
        for tokens in messages {
            var run: [SonioxToken] = []
            for token in tokens {
                if token.isFinalizeMarker {
                    for i in slicers.indices { slicers[i].apply(run) }
                    run = []
                    for i in slicers.indices { slicers[i].reached(marker: marker) }
                    marker += 1
                } else {
                    run.append(token)
                }
            }
            for i in slicers.indices { slicers[i].apply(run) }
        }
    }

    /// Recorded 2026-12-06 against stt-rt-v5, two-way zh↔es: press, Chinese
    /// question, release; a Spanish answer (not held); press, the question
    /// again, release. Markers: 1 press, 2 release, 3 press, 4 release.
    @Test func realTwoWayStreamSlicesOnlyMyHeldWords() throws {
        let url = try #require(Bundle(for: FixtureToken.self).url(forResource: "soniox-two-way-zh-es", withExtension: "json"))
        let messages = try JSONDecoder().decode([[SonioxToken]].self, from: Data(contentsOf: url))
        var first = UtteranceSlicer(openMarker: 1, myLanguage: "zh", expectsTranslation: true)
        first.released(closeMarker: 2)
        var second = UtteranceSlicer(openMarker: 3, myLanguage: "zh", expectsTranslation: true)
        second.released(closeMarker: 4)
        var slicers = [first, second]
        run(messages, slicers: &slicers)

        #expect(slicers[0].isComplete)
        #expect(slicers[0].original == "你好，请问去火车站怎么走？")
        #expect(slicers[0].translation == "Hola, ¿por dónde se va a la estación de tren?")
        #expect(slicers[1].isComplete)
        #expect(slicers[1].translation.trimmingCharacters(in: .whitespaces) == "Hola, ¿por dónde se va a la estación de tren?")
        // The other person's Spanish answer (between the windows) is in neither.
        #expect(!slicers[0].translation.contains("Siga"))
        #expect(!slicers[1].original.contains("Siga"))
    }

    @Test func theOtherPersonTalkingDuringTheHoldIsLeftOut() {
        var s = UtteranceSlicer(openMarker: 1, myLanguage: "zh", expectsTranslation: true)
        s.reached(marker: 1)
        s.apply([spoken("请问", "zh"), spoken(" Sí", "es")])
        s.apply([translated("Disculpe", into: "es", from: "zh"), translated("是", into: "zh", from: "es")])
        s.released(closeMarker: 2)
        s.reached(marker: 2)
        #expect(s.original == "请问")
        #expect(s.translation == "Disculpe")
        #expect(s.isComplete)
    }

    @Test func wordsBeforeThePressMarkerDontCount() {
        var s = UtteranceSlicer(openMarker: 1, myLanguage: "zh", expectsTranslation: true)
        s.apply([spoken("刚才的话", "zh"), translated("Lo de antes", into: "es", from: "zh")])
        s.reached(marker: 1)
        s.apply([spoken("现在", "zh"), translated("Ahora", into: "es", from: "zh")])
        #expect(s.translation == "Ahora")
    }

    /// A translation that arrives after the closing `<fin>` still belongs to
    /// the window; the window isn't complete until it has.
    @Test func lateTranslationAfterTheClosingMarker() {
        var s = UtteranceSlicer(openMarker: 1, myLanguage: "zh", expectsTranslation: true)
        s.reached(marker: 1)
        s.released(closeMarker: 2)
        s.apply([spoken("谢谢", "zh")])
        s.reached(marker: 2)
        #expect(!s.isComplete)
        s.apply([translated("Gracias", into: "es", from: "zh")])
        #expect(s.isComplete)
        #expect(s.translation == "Gracias")
        // Later speech of mine (not held) is not added.
        s.apply([spoken("再见", "zh"), translated("Adiós", into: "es", from: "zh")])
        #expect(s.translation == "Gracias")
    }

    /// Their language unknown: one-way into my language marks my words
    /// "none" and nothing gets translated.
    @Test func oneWayWindowCollectsMyUntranslatedWords() {
        var s = UtteranceSlicer(openMarker: 1, myLanguage: "zh", expectsTranslation: false)
        s.reached(marker: 1)
        s.apply([SonioxToken(text: "请问厕所在哪", isFinal: true, translationStatus: "none", language: "zh")])
        s.released(closeMarker: 2)
        s.reached(marker: 2)
        #expect(s.isComplete)
        #expect(s.hasSpeech)
        #expect(s.original == "请问厕所在哪")
        #expect(s.translation.isEmpty)
    }

    @Test func emptyWindowHasNoSpeech() {
        var s = UtteranceSlicer(openMarker: 1, myLanguage: "zh", expectsTranslation: true)
        s.reached(marker: 1)
        s.released(closeMarker: 2)
        s.reached(marker: 2)
        #expect(s.isComplete)
        #expect(!s.hasSpeech)
    }

    @Test func finishedSentencesCanBeSynthesizedBeforeRelease() {
        var s = UtteranceSlicer(openMarker: 1, myLanguage: "zh", expectsTranslation: true)
        s.reached(marker: 1)
        s.apply([spoken("你好。", "zh"), translated("Hola.", into: "es", from: "zh")])
        s.apply([spoken("请问", "zh")])
        #expect(s.takeFinishedSentences() == nil) // translation of "请问" still on its way
        s.apply([translated(" Disculpe,", into: "es", from: "zh")])
        #expect(s.takeFinishedSentences() == "Hola.")
        #expect(s.takeFinishedSentences() == nil)
        s.apply([spoken("车站在哪？", "zh"), translated(" ¿dónde está la estación?", into: "es", from: "zh")])
        #expect(s.takeRest() == " Disculpe, ¿dónde está la estación?")
        #expect(s.takeRest() == nil)
    }
}

@MainActor
struct HoldGestureTests {
    private let t0 = Date(timeIntervalSince1970: 1000)

    @Test func pressUnder300msDoesNothing() {
        var g = HoldGesture()
        g.press(at: t0)
        #expect(g.release(at: t0.addingTimeInterval(0.29)) == .tooShort)
    }

    @Test func holdAndReleaseSpeaks() {
        var g = HoldGesture()
        g.press(at: t0)
        #expect(g.release(at: t0.addingTimeInterval(0.31)) == .speak)
        #expect(!g.isPressed)
    }

    @Test func slidingOffTheBarCancels() {
        var g = HoldGesture()
        g.press(at: t0)
        let crossed = g.move(inside: false) // edge crossed: haptic tick
        let again = g.move(inside: false) // no change
        #expect(crossed)
        #expect(!again)
        #expect(g.isOutside)
        #expect(g.release(at: t0.addingTimeInterval(2)) == .cancelled)
    }

    @Test func slidingBackOnTheBarStillSpeaks() {
        var g = HoldGesture()
        g.press(at: t0)
        g.move(inside: false)
        g.move(inside: true)
        #expect(g.release(at: t0.addingTimeInterval(2)) == .speak)
    }

    @Test func releasePositionDecides() {
        var g = HoldGesture()
        g.press(at: t0)
        #expect(g.release(at: t0.addingTimeInterval(2), inside: false) == .cancelled)
    }
}

@MainActor
struct TheirLanguageTests {
    private let end = SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)

    /// One complete sentence: final words, then the endpoint.
    private func sentence(_ parts: (String, String)...) -> [SonioxToken] {
        parts.map { spoken($0.0, $0.1) } + [end]
    }

    /// Feeds outside #expect (observe mutates).
    private func feed(_ d: inout TheirLanguageDetector, _ tokens: [SonioxToken]) -> String? {
        d.observe(tokens)
    }

    /// Measured 2026-12-06: a lone "¿Sí?" came back as English "See?".
    @Test func shortSentencesNeverLock() {
        var d = TheirLanguageDetector(myLanguage: "zh")
        let a = feed(&d, sentence(("See?", "en")))
        let b = feed(&d, sentence(("Claro.", "es")))
        #expect(a == nil)
        #expect(b == nil)
        #expect(d.detected == nil)
    }

    /// Nothing locks before the sentence ends, however many letters.
    @Test func waitsForTheEndOfTheSentence() {
        var d = TheirLanguageDetector(myLanguage: "zh")
        let a = feed(&d, [spoken("Siga recto dos calles y luego gire", "es")])
        #expect(a == nil)
        #expect(d.detected == nil)
        let b = feed(&d, [spoken(" a la izquierda.", "es"), end])
        #expect(b == "es")
    }

    /// The start mis-tagged English, the rest Spanish: still clearly Spanish.
    @Test func aMisTaggedStartDoesntDecide() {
        var d = TheirLanguageDetector(myLanguage: "zh")
        let a = feed(&d, sentence(("Claro.", "en"), (" Siga recto dos calles y luego gire a la izquierda.", "es")))
        #expect(a == "es")
    }

    /// A wrong lock switches after two sentences in another language; my
    /// sentences in between don't interrupt the count.
    @Test func twoSentencesInAnotherLanguageSwitch() {
        var d = TheirLanguageDetector(myLanguage: "zh")
        let results = [
            feed(&d, sentence(("Narrow. Cigar. Rectal.", "en"))), // the self-test's mishearing: locks en
            feed(&d, sentence(("Siga recto dos calles.", "es"))), // one
            feed(&d, sentence(("请问火车站怎么走？", "zh"))), // mine: ignored
            feed(&d, sentence(("La estación está al lado.", "es"))), // two: switch
        ]
        #expect(results == ["en", nil, nil, "es"])
        #expect(d.detected == "es")
    }

    @Test func aSentenceInTheLockedLanguageResetsTheCount() {
        var d = TheirLanguageDetector(myLanguage: "zh")
        let results = [
            feed(&d, sentence(("Claro, siga recto dos calles.", "es"))),
            feed(&d, sentence(("Sure, go straight on please.", "en"))),
            feed(&d, sentence(("La estación está al lado.", "es"))), // back to Spanish
            feed(&d, sentence(("Then turn left at the park.", "en"))), // the count starts again
        ]
        #expect(results == ["es", nil, nil, nil])
        #expect(d.detected == "es")
    }

    @Test func myOwnWordsAndTranslationsNeverCount() {
        var d = TheirLanguageDetector(myLanguage: "zh")
        let a = feed(&d, [spoken("你好你好你好你好你好", "zh"), translated("Hola hola hola hola", into: "es", from: "zh"), end])
        #expect(a == nil)
        #expect(d.detected == nil)
    }

    @Test func aMixedSentenceWaitsForAClearWinner() {
        var d = TheirLanguageDetector(myLanguage: "zh")
        let a = feed(&d, sentence(("Okay okay okay", "en"), (" gracias amigo", "es"))) // 12 vs 12
        let b = feed(&d, sentence(("Muchas gracias señor, es usted muy amable.", "es")))
        #expect(a == nil)
        #expect(b == "es")
    }

    /// CJK characters weigh 3: a short Chinese reply can count.
    @Test func shortCJKSentencesCount() {
        var d = TheirLanguageDetector(myLanguage: "en")
        #expect(TheirLanguageDetector.weight("没问题。") == 9)
        let a = feed(&d, sentence(("好的，没问题。", "zh")))
        #expect(a == "zh")
    }

    @Test func unsupportedLanguagesAreIgnored() {
        var d = TheirLanguageDetector(myLanguage: "zh")
        d.supported.remove("es")
        let a = feed(&d, sentence(("Muchas gracias amigo mío.", "es")))
        #expect(a == nil)
    }

    @Test func recentLanguagesNewestFirst() {
        var stored = ""
        stored = RecentLanguages.adding("es", to: stored)
        stored = RecentLanguages.adding("fr", to: stored)
        stored = RecentLanguages.adding("es", to: stored)
        #expect(stored == "es,fr")
        let choices = RecentLanguages.quickChoices(recent: stored, myLanguage: "zh")
        #expect(Array(choices.prefix(2)) == ["es", "fr"])
        #expect(!choices.contains("zh"))
        #expect(Set(choices).count == choices.count)
    }
}

@MainActor
struct FaceToFaceConfigTests {
    private let settings = CaptionSettings(sourceLang: "en", targetLang: "zh", terms: "", background: "")

    private func json(_ config: SonioxConfig) throws -> [String: Any] {
        try #require(JSONSerialization.jsonObject(with: JSONEncoder().encode(config)) as? [String: Any])
    }

    @Test func autoRunsOneWayIntoMyLanguage() throws {
        let config = settings.faceToFaceConfig(theirs: Language.auto, recent: ["es"])
        let translation = try #require(try json(config)["translation"] as? [String: String])
        #expect(translation == ["type": "one_way", "target_language": "zh"])
        #expect(config.languageHints.first == "zh")
        #expect(config.languageHints.contains("es"))
    }

    @Test func knownLanguageRunsTwoWay() throws {
        let config = settings.faceToFaceConfig(theirs: "es")
        let object = try json(config)
        #expect(object["translation"] as? [String: String] == ["type": "two_way", "language_a": "zh", "language_b": "es"])
        #expect(object["language_hints"] as? [String] == ["zh", "es"])
        #expect(config.isTwoWay)
        #expect(object["api_key"] == nil) // the key goes in the connection's header
        #expect(try json(settings.faceToFaceConfig(theirs: Language.auto))["api_key"] == nil)
    }

    /// Caption mode must send exactly what it sent before.
    @Test func captionModeConfigIsUnchanged() throws {
        let object = try json(settings.sonioxConfig())
        #expect(object["translation"] as? [String: String] == ["type": "one_way", "target_language": "zh"])
        #expect(object["language_hints"] as? [String] == ["en"])
        #expect(object["enable_language_identification"] as? Bool == true)
        let same = CaptionSettings(sourceLang: "zh", targetLang: "zh", terms: "", background: "").sonioxConfig()
        #expect(try json(same)["translation"] == nil)
    }

    @Test func unsupportedPairIsRecognized() {
        #expect(SonioxConfig.isUnsupportedTwoWay(SonioxServerError(code: 400, message: "Two way translation between zh and cy is not supported.")))
        #expect(!SonioxConfig.isUnsupportedTwoWay(SonioxServerError(code: 400, message: "Invalid language hint.")))
        #expect(!SonioxConfig.isUnsupportedTwoWay(SonioxServerError(code: 402, message: "Two way translation between zh and cy is not supported.")))
    }
}

/// One rule for both modes (2026-12-08): translation big, original small;
/// no translation → original big; a "…" while the translation is on its way;
/// a row never swaps its big line.
@MainActor
struct CaptionLinesTests {
    private func token(_ text: String, final: Bool = true, status: String? = "original") -> SonioxToken {
        SonioxToken(text: text, isFinal: final, translationStatus: status)
    }

    private func translation(_ text: String) -> SonioxToken {
        SonioxToken(text: text, isFinal: true, translationStatus: "translation")
    }

    private func lines(_ t: Transcript, _ row: CaptionRow, listening: Bool = true) -> CaptionLines {
        CaptionLines(source: row.source, target: row.target, liveSource: "", liveTarget: "",
                     translated: row.expectsTranslation, awaiting: listening && t.rowsAwaitingTranslation.contains(row.id))
    }

    @Test func translatedSpeechShowsTheTranslationBig() {
        let l = CaptionLines(source: "Hola", target: "你好", liveSource: " que", liveTarget: "吗", translated: true, awaiting: true)
        #expect(l == CaptionLines(big: "你好", bigLive: "吗", small: "Hola", smallLive: " que"))
    }

    /// The live row alone (both lines live): no leading space on either line.
    @Test func liveLinesDropTheLeadingSpace() {
        let l = CaptionLines(source: "", target: "", liveSource: " ¿Dónde está", liveTarget: " 在哪", translated: true, awaiting: true)
        #expect(l.bigLive == "在哪")
        #expect(l.smallLive == "¿Dónde está")
        let pending = CaptionLines(source: "", target: "", liveSource: " ¿Dónde", liveTarget: "", translated: true, awaiting: true)
        #expect(pending.placeholder)
        #expect(pending.smallLive == "¿Dónde")
        let mine = CaptionLines(source: "", target: "", liveSource: " 好的", liveTarget: "", translated: false, awaiting: true)
        #expect(mine.bigLive == "好的")
        // Continuing a line keeps the space between words.
        let more = CaptionLines(source: "Hola", target: "你好", liveSource: " que", liveTarget: "吗", translated: true, awaiting: true)
        #expect(more.smallLive == " que")
    }

    @Test func captionModeTranslatedRowShowsTheTranslationBig() {
        let t = Transcript()
        t.apply([token("Hello there.")])
        t.apply([translation("你好。")])
        let l = lines(t, t.rows[0])
        #expect(l.big == "你好。")
        #expect(l.small == "Hello there.")
    }

    /// Captions only (their language = mine): tokens carry no status.
    @Test func captionsOnlyShowTheOriginalBig() {
        let t = Transcript()
        t.apply([token("我们开会吧。", status: nil)])
        #expect(!t.rows[0].expectsTranslation)
        let l = lines(t, t.rows[0])
        #expect(l == CaptionLines(big: "我们开会吧。", bigLive: "", small: "", smallLive: ""))
    }

    /// Speech already in my language (`none`): original big, nothing small.
    @Test func speechInMyLanguageShowsTheOriginalBig() {
        let t = Transcript()
        t.apply([token("然后我们去吃饭。", status: "none")])
        let l = lines(t, t.rows[0])
        #expect(l.big == "然后我们去吃饭。")
        #expect(l.small.isEmpty)
        #expect(!l.placeholder)
    }

    @Test func pendingTranslationShowsDotsBigThenTheTranslationInTheSameSlot() {
        let t = Transcript()
        t.apply([token("How are", final: false)])
        // The live text is already known to be translated: "…" over the speech.
        #expect(t.liveTranslated)
        let live = CaptionLines(source: "", target: "", liveSource: t.liveSource, liveTarget: "", translated: t.liveTranslated, awaiting: true)
        #expect(live.placeholder)
        #expect(live.smallLive == "How are")
        t.apply([token("How are you?")])
        let pending = lines(t, t.rows[0])
        #expect(pending.placeholder)
        #expect(pending.small == "How are you?")
        t.apply([translation("你好吗？")])
        let done = lines(t, t.rows[0])
        #expect(!done.placeholder)
        #expect(done.big == "你好吗？")
        #expect(done.small == "How are you?")
    }

    /// "Hi hello 小朋友": passthrough merged into the translation line.
    @Test func mixedRowFollowsTheTranslatedRule() {
        let t = Transcript()
        t.apply([token("Hi"), token(" hello")])
        t.apply([translation("你好你好，")])
        t.apply([token(" 小朋友", status: "none")])
        let l = lines(t, t.rows[0])
        #expect(l.big == "你好你好， 小朋友")
        #expect(l.small == "Hi hello 小朋友")
    }

    /// A row that started in my language doesn't turn into a translated row:
    /// speech to translate after it starts a row of its own.
    @Test func translatedSpeechAfterMyLanguageStartsItsOwnRow() {
        let t = Transcript()
        t.apply([token("好的，", status: "none")])
        t.apply([token("see you tomorrow.")])
        #expect(t.rows.map(\.source) == ["好的，", "see you tomorrow."])
        #expect(t.rows.map(\.expectsTranslation) == [false, true])
    }

    @Test func noDotsOnceTheSessionStops() {
        let t = Transcript()
        t.apply([token("This won’t get translated")])
        t.apply([token(" in time", final: false)])
        t.commitLive()
        for row in t.rows {
            let l = lines(t, row, listening: false)
            #expect(!l.placeholder)
            #expect(l.big == row.source) // the speech, big
        }
    }

    /// A newer row took over: the older one's translation can't come any more.
    @Test func noDotsOnAnOlderRowWhoseTranslationWontCome() {
        let t = Transcript()
        t.apply([token("First."), SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)])
        t.apply([token("Second.")])
        let first = lines(t, t.rows[0])
        #expect(!first.placeholder)
        #expect(first.big == "First.")
        #expect(lines(t, t.rows[1]).placeholder) // the newest still waits
    }

    /// Replays recorded sessions message by message: no row ever switches its
    /// big line between the original and the translation slot, and live text
    /// shown apart becomes a row of the kind it was shown as.
    @Test(arguments: ["soniox-session", "soniox-mixed-session", "soniox-two-way-zh-es"])
    func recordedSessionsNeverFlip(_ fixture: String) throws {
        let url = try #require(Bundle(for: FixtureToken.self).url(forResource: fixture, withExtension: "json"))
        let messages = try JSONDecoder().decode([[SonioxToken]].self, from: Data(contentsOf: url))
        let t = Transcript()
        var kind: [Int: Bool] = [:]
        var liveKindShownApart: Bool?
        var flips: [String] = []
        for (n, tokens) in messages.enumerated() {
            let known = Set(t.rows.map(\.id))
            t.apply(tokens.filter { $0.text != "<fin>" })
            for row in t.rows {
                let l = lines(t, row)
                let translationSlot = l.placeholder || (row.expectsTranslation && l.big == row.target)
                if let before = kind[row.id], before != translationSlot { flips.append("message \(n), row \(row.id): \(row.source)") }
                if kind[row.id] == nil, !known.contains(row.id), let shown = liveKindShownApart, shown != translationSlot {
                    flips.append("message \(n), new row \(row.id) was shown live as \(shown ? "translated" : "untranslated")")
                }
                kind[row.id] = translationSlot
            }
            let hasLive = !t.liveSource.isEmpty || !t.liveTarget.isEmpty
            liveKindShownApart = hasLive && t.liveStartsNewRow ? t.liveTranslated : nil
        }
        #expect(flips.isEmpty, "\(flips)")
        #expect(!t.rows.isEmpty)
        // Stopped: no "…" anywhere.
        t.commitLive()
        #expect(t.rows.allSatisfy { !lines(t, $0, listening: false).placeholder })
    }
}

@MainActor
struct TranscriptLanguageTests {
    @Test func rowsKnowWhichLanguageTheyWereSpokenIn() {
        let t = Transcript()
        t.apply([spoken("你好", "zh"), translated("Hola", into: "es", from: "zh")])
        t.apply([spoken("Sí claro", "es")])
        #expect(t.rows.map(\.sourceLanguage) == ["zh", "es"])
    }

    @Test func removedRowsDontSwallowTheNextWords() {
        let t = Transcript()
        t.apply([spoken("一", "zh")])
        t.apply([spoken("二", "zh"), SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)])
        t.apply([spoken("三", "zh")])
        let last = t.rows.last!.id
        t.removeRows([last])
        t.apply([spoken("四", "zh")])
        #expect(t.rows.map(\.source) == ["一二", "四"])
    }
}

// MARK: - Playback

/// Records what would have been played; `finish()` plays everything queued.
@MainActor
final class FakeOutput: AudioOutput {
    var prepares = 0
    var scheduled: [Data] = []
    var stops = 0
    private var queue: [() -> Void] = []

    func prepare() { prepares += 1 }
    func start() throws {}
    func schedule(_ pcm: Data, played: @escaping @MainActor () -> Void) {
        scheduled.append(pcm)
        queue.append(played)
    }
    func stop() {
        stops += 1
        queue = [] // AVAudioPlayerNode.stop drops what's queued
    }
    func finish() {
        let pending = queue
        queue = []
        pending.forEach { $0() }
    }
}

/// A speech engine that "synthesizes" instantly and counts calls.
@MainActor
final class FakeEngine: SpeechEngine {
    let kind = SpeechEngineKind.system
    var calls: [String] = []
    var languages: [String] = []
    var prepares = 0
    /// Languages whose voice never produces anything and never ends (a stalled voice).
    var hangs: Set<String> = []
    private var stalled: [AsyncThrowingStream<Data, Error>.Continuation] = []
    func prepare(language: String) { prepares += 1 }
    func synthesize(_ text: String, language: String) -> AsyncThrowingStream<Data, Error> {
        calls.append(text)
        languages.append(language)
        if hangs.contains(language) {
            let (stream, continuation) = AsyncThrowingStream.makeStream(of: Data.self, throwing: Error.self)
            stalled.append(continuation)
            return stream
        }
        return AsyncThrowingStream { c in
            c.yield(Data(text.utf8))
            c.finish()
        }
    }
}

private func waitUntil(_ condition: @MainActor () -> Bool) async {
    for _ in 0..<200 where !condition() { try? await Task.sleep(for: .milliseconds(10)) }
}

@MainActor
struct PlaybackTests {
    /// F2F-05: "点重播时，正在播的立刻停，新的开始播".
    @Test func playingAnotherSentenceStopsTheCurrentOneAtOnce() async {
        let output = FakeOutput()
        let player = SpeechPlayer(output: output)
        let (slow, slowFeed) = AsyncThrowingStream.makeStream(of: Data.self, throwing: Error.self)
        player.play(key: "A", audio: slow)
        slowFeed.yield(Data([1]))
        await waitUntil { output.scheduled.count == 1 }
        #expect(player.playingKey == "A")

        let (fast, fastFeed) = AsyncThrowingStream.makeStream(of: Data.self, throwing: Error.self)
        player.play(key: "B", audio: fast)
        #expect(output.stops == 1)
        #expect(player.playingKey == "B")
        slowFeed.yield(Data([2])) // late audio of A: ignored
        fastFeed.yield(Data([3]))
        fastFeed.finish()
        await waitUntil { output.scheduled.count == 2 }
        try? await Task.sleep(for: .milliseconds(50))
        #expect(output.scheduled == [Data([1]), Data([3])])

        output.finish()
        await waitUntil { !player.isPlaying }
        #expect(player.playingKey == nil)
    }

    @Test func playingStateFollowsTheAudio() async {
        let output = FakeOutput()
        let player = SpeechPlayer(output: output)
        var changes: [Bool] = []
        player.onPlayingChanged = { changes.append($0) }
        player.play(key: "A", audio: AsyncThrowingStream { c in
            c.yield(Data([1]))
            c.yield(Data([2]))
            c.finish()
        })
        await waitUntil { output.scheduled.count == 2 }
        try? await Task.sleep(for: .milliseconds(30))
        #expect(player.isPlaying) // queued, not yet heard
        output.finish()
        await waitUntil { !player.isPlaying }
        #expect(changes == [true, false])
    }
}

/// An output that iOS can take away (a call), and that counts its starts.
@MainActor
private final class InterruptibleOutput: AudioOutput {
    var starts = 0
    var stops = 0
    var onInterrupted: (@MainActor () -> Void)?
    func start() throws { starts += 1 }
    func schedule(_ pcm: Data, played: @escaping @MainActor () -> Void) {} // never heard
    func stop() { stops += 1 }
}

@MainActor
struct PlaybackInterruptionTests {
    /// A call takes the audio while the phone speaks: what was queued is
    /// never heard, so nothing would end the sentence.
    @Test func aCallEndsTheSentence() async {
        let output = InterruptibleOutput()
        let player = SpeechPlayer(output: output)
        player.play(key: "A", audio: AsyncThrowingStream { $0.yield(Data([1, 0])); $0.finish() })
        await waitUntil { output.starts == 1 }
        try? await Task.sleep(for: .milliseconds(50))
        #expect(player.isPlaying)
        output.onInterrupted?()
        #expect(!player.isPlaying) // the microphone unmutes
        #expect(output.stops == 1)
    }

    /// Stopped in the same breath: the output must not be started after that,
    /// nothing would let it go again.
    @Test func stoppedBeforeItBeganNeverStartsTheOutput() async {
        let output = InterruptibleOutput()
        let player = SpeechPlayer(output: output)
        player.play(key: "A", audio: AsyncThrowingStream { $0.yield(Data([1, 0])); $0.finish() })
        player.stop()
        try? await Task.sleep(for: .milliseconds(80))
        #expect(output.starts == 0)
    }
}

@MainActor
struct FaceToFaceControllerTests {
    private func make() -> (FaceToFace, FakeOutput, FakeEngine, Captioner, UserDefaults) {
        let defaults = UserDefaults(suiteName: "f2f-tests-\(UUID().uuidString)")!
        defaults.set("zh", forKey: Prefs.targetLang)
        defaults.set("es", forKey: Prefs.sourceLang)
        let output = FakeOutput()
        let engine = FakeEngine()
        let captioner = Captioner(api: APIClient())
        let f2f = FaceToFace(captioner: captioner, player: SpeechPlayer(output: output), api: nil, defaults: defaults, engine: engine)
        return (f2f, output, engine, captioner, defaults)
    }

    /// F2F-07: the microphone is muted while the phone speaks, and a moment after.
    @Test func microphoneIsMutedWhileSpeaking() async {
        let (f2f, output, _, captioner, _) = make()
        f2f.replay(.init(id: "s1", text: "Hola", language: "es"))
        await waitUntil { output.scheduled.count == 1 }
        #expect(captioner.micMuted)
        output.finish()
        await waitUntil { f2f.playingID == nil }
        #expect(captioner.micMuted) // room echo tail
        await waitUntil { !captioner.micMuted }
        #expect(!captioner.micMuted)
    }

    /// F2F-05: synthesized once, replayed from the cache.
    @Test func replayUsesTheCache() async {
        let (f2f, output, engine, _, _) = make()
        let sentence = FaceToFace.Sentence(id: "s1", text: "Hola", language: "es")
        f2f.replay(sentence)
        await waitUntil { output.scheduled.count == 1 }
        output.finish()
        await waitUntil { f2f.playingID == nil }
        try? await Task.sleep(for: .milliseconds(20))
        f2f.replay(sentence)
        await waitUntil { output.scheduled.count == 2 }
        #expect(engine.calls == ["Hola"])
        #expect(output.scheduled == [Data("Hola".utf8), Data("Hola".utf8)])
    }

    @Test func replayButtonOnlyOnMyOwnTranslatedRows() {
        let (f2f, _, _, _, _) = make()
        var mine = CaptionRow(id: 1, at: .now, source: "你好", closed: true)
        mine.spokenLanguages = ["zh": 2]
        mine.segments = [.init(translated: true, text: "Hola")]
        var theirs = CaptionRow(id: 2, at: .now, source: "Hola", closed: true)
        theirs.spokenLanguages = ["es": 4]
        theirs.segments = [.init(translated: true, text: "你好")]
        #expect(f2f.sentence(for: mine) == .init(id: "row-1", text: "Hola", language: "es"))
        #expect(f2f.sentence(for: theirs) == nil)
    }

    /// Soniox refusing the pair: a clear message, back to Auto (one-way captions).
    @Test func unsupportedPairFallsBackToOneWay() {
        let (f2f, _, _, captioner, defaults) = make()
        captioner.onTwoWayUnsupported?("Two way translation between zh and es is not supported.")
        #expect(f2f.theirLanguage == Language.auto) // for this session
        #expect(defaults.string(forKey: Prefs.sourceLang) == "es") // the setting stays (caption mode can use it)
        #expect(f2f.notice?.isEmpty == false)
    }
}

// MARK: - Owner feedback 2026-12-06: instant press, one hold = one sentence

@MainActor
struct TalkPadTests {
    /// The look and the haptic come from the touch itself; the 0.3 s rule
    /// only decides whether anything is spoken.
    @Test func pressFeedbackIsImmediateAndIndependentOfTheMinimumHold() {
        let t0 = Date(timeIntervalSince1970: 1000)
        var pad = TalkPad()
        var gesture = HoldGesture()
        #expect(pad.touchDown() == .press)
        gesture.press(at: t0)
        #expect(pad.look == .pressed) // at once, no time has passed
        #expect(pad.touchUp(inside: true) == .release) // felt like a release…
        #expect(gesture.release(at: t0.addingTimeInterval(0.1)) == .tooShort) // …but nothing is spoken
        #expect(pad.look == .idle)
    }

    @Test func slidingOffLooksAndFeelsDifferentFromReleasing() {
        var pad = TalkPad()
        _ = pad.touchDown()
        #expect(pad.touchMoved(inside: true) == nil)
        #expect(pad.touchMoved(inside: false) == .edge)
        #expect(pad.look == .cancelArmed)
        #expect(pad.touchMoved(inside: false) == nil)
        #expect(pad.touchUp(inside: false) == .cancel)
        #expect(TalkPad.Haptic.cancel != .release)
    }

    @Test func movesWithoutAPressDoNothing() {
        var pad = TalkPad()
        #expect(pad.touchMoved(inside: false) == nil)
        #expect(pad.look == .idle)
    }
}

/// A held turn with several Soniox endpoints, the other person cutting in.
/// Markers: 1 opens the window, 2 closes it.
private let heldTurn: [[SonioxToken]] = [
    [SonioxToken(text: "<fin>", isFinal: true, translationStatus: "original", language: "zh")],
    [spoken("你好。", "zh"), SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)],
    [translated("Hola.", into: "es", from: "zh")],
    // The other person, inside the window:
    [spoken("¿Sí?", "es"), translated("是吗？", into: "zh", from: "es"), SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)],
    [spoken("请问", "zh")],
    [spoken("车站在哪？", "zh"), SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)],
    [translated(" ¿Dónde está la estación?", into: "es", from: "zh"),
     SonioxToken(text: "<fin>", isFinal: true, translationStatus: "original", language: "zh")],
]

@MainActor
struct OneHoldOneRowTests {
    /// Applies messages like `Captioner.deliver` does, numbering `<fin>`s 1, 2, …
    private func play(_ messages: [[SonioxToken]], into transcript: Transcript,
                      events: ((Captioner.StreamEvent) -> Void)? = nil) {
        var marker = 1
        for message in messages {
            Captioner.splitAtMarkers(message) { run in
                transcript.apply(run)
                if !run.isEmpty { events?(.tokens(run)) }
            } marker: {
                events?(.marker(marker))
                marker += 1
            }
        }
    }

    @Test func endpointsInsideTheHoldDontSplitMyRow() {
        let t = Transcript()
        play(heldTurn, into: t) { event in
            if case .marker(1) = event { t.beginHold(language: "zh") }
            if case .marker(2) = event { t.stopHoldSpeech(); t.endHold() }
        }
        #expect(t.rows.map(\.source) == ["你好。请问车站在哪？", "¿Sí?"])
        #expect(t.rows.map(\.target) == ["Hola. ¿Dónde está la estación?", "是吗？"])
        #expect(t.rows.map(\.closed) == [true, true])
    }

    @Test func withoutAHoldTheSameWordsSplitAsBefore() {
        let t = Transcript()
        play(heldTurn, into: t) // no hold: caption-mode behaviour
        #expect(t.rows.count == 3)
        #expect(t.rows.map(\.source) == ["你好。", "¿Sí?", "请问车站在哪？"])
    }

    @Test func lateTranslationStillJoinsTheHeldRowButLaterSpeechDoesnt() {
        let t = Transcript()
        t.beginHold(language: "zh")
        t.apply([spoken("谢谢", "zh")])
        t.stopHoldSpeech() // closing marker came back
        t.apply([translated("Gracias", into: "es", from: "zh")])
        t.endHold()
        t.apply([spoken("再见", "zh")])
        #expect(t.rows.map(\.source) == ["谢谢", "再见"])
        #expect(t.rows.first?.target == "Gracias")
    }

    @Test func slicerSeesTheWholeHoldAsOneSentence() {
        var slicer = UtteranceSlicer(openMarker: 1, myLanguage: "zh", expectsTranslation: true)
        slicer.released(closeMarker: 2)
        let t = Transcript()
        play(heldTurn, into: t) { event in
            switch event {
            case let .tokens(tokens): slicer.apply(tokens)
            case let .marker(id): slicer.reached(marker: id)
            }
        }
        #expect(slicer.isComplete)
        #expect(slicer.original == "你好。请问车站在哪？")
        #expect(slicer.translation == "Hola. ¿Dónde está la estación?")
    }

    /// End to end through the controller: one row, one spoken utterance
    /// (early-synthesized part + the rest, back to back under one id), one
    /// replay item that plays the whole thing from the cache.
    @Test func oneHoldIsOneRowOneUtteranceOneReplay() async throws {
        let defaults = UserDefaults(suiteName: "f2f-hold-\(UUID().uuidString)")!
        defaults.set("zh", forKey: Prefs.targetLang)
        defaults.set("es", forKey: Prefs.sourceLang)
        let output = FakeOutput()
        let engine = FakeEngine()
        let captioner = Captioner(api: APIClient())
        let f2f = FaceToFace(captioner: captioner, player: SpeechPlayer(output: output), api: nil, defaults: defaults, engine: engine)
        captioner.startForTesting(config: CaptionSettings(sourceLang: "auto", targetLang: "zh", terms: "", background: "").faceToFaceConfig(theirs: "es"))

        f2f.press()
        #expect(f2f.talk == .holding) // synchronously
        #expect(engine.prepares == 0) // slower work waits until after the touch is shown
        await waitUntil { engine.prepares > 0 }
        #expect(engine.prepares == 1)

        let send: (Captioner.StreamEvent) -> Void = { captioner.onStreamEvent?($0) }
        play(Array(heldTurn.dropLast()), into: captioner.transcript, events: send)
        #expect(engine.calls == ["Hola."]) // the finished first sentence, synthesized early

        try await Task.sleep(for: .milliseconds(350)) // past the 0.3 s minimum
        f2f.release(inside: true)
        #expect(f2f.talk == .preparing)
        // The last message: translation of the second sentence, then the closing <fin> (id 2).
        Captioner.splitAtMarkers(heldTurn.last!) { run in
            captioner.transcript.apply(run)
            if !run.isEmpty { send(.tokens(run)) }
        } marker: {
            send(.marker(2))
        }

        let rows = captioner.transcript.rows
        let mine = try #require(rows.first { $0.sourceLanguage == "zh" })
        #expect(rows.filter { $0.sourceLanguage == "zh" }.count == 1)
        #expect(rows.contains { $0.source == "¿Sí?" })
        let sentence = try #require(f2f.sentence(for: mine))
        #expect(sentence.text == "Hola. ¿Dónde está la estación?")
        #expect(engine.calls == ["Hola.", " ¿Dónde está la estación?"])

        await waitUntil { output.scheduled.count == 2 }
        #expect(f2f.playingID == sentence.id) // both parts under one utterance
        output.finish()
        await waitUntil { f2f.playingID == nil }
        try await Task.sleep(for: .milliseconds(20))

        f2f.replay(sentence)
        await waitUntil { output.scheduled.count == 3 }
        #expect(engine.calls.count == 2) // from the cache
        #expect(output.scheduled.last == Data("Hola. ¿Dónde está la estación?".utf8))
    }
}

// MARK: - Owner feedback round 2: haptics while recording, toggle, full-screen button

/// Records what the app asks of the audio session (`log`: everything, in order).
nonisolated final class FakeSession: RecordingSession, @unchecked Sendable {
    var categories: [AVAudioSession.Category] = []
    var allowCalls: [Bool] = []
    var allowHapticsAndSystemSoundsDuringRecording = false
    var log: [String] = []

    func setCategory(_ category: AVAudioSession.Category, mode: AVAudioSession.Mode, options: AVAudioSession.CategoryOptions) throws {
        categories.append(category)
        log.append(category == .record ? "record" : "playAndRecord")
    }

    func activate() throws { log.append("activate") }
    func deactivate() throws { log.append("deactivate") }
    func forceSpeaker() { log.append("speaker") }

    func setAllowHapticsAndSystemSoundsDuringRecording(_ inValue: Bool) throws {
        allowCalls.append(inValue)
        allowHapticsAndSystemSoundsDuringRecording = inValue
    }
}

@MainActor
struct AudioSessionTests {
    /// iOS mutes haptics while recording unless the session opts in
    /// (AVAudioSession.h: "Default value is NO").
    @Test func faceToFaceAllowsHapticsWhileRecording() throws {
        let session = FakeSession()
        try AudioRoute.configure(session, loudspeaker: true)
        #expect(session.categories == [.playAndRecord])
        #expect(session.allowCalls == [true])
    }

    @Test func captionModeLeavesTheSessionAsBefore() throws {
        let session = FakeSession()
        try AudioRoute.configure(session, loudspeaker: false)
        #expect(session.categories == [.record])
        #expect(session.allowCalls.isEmpty) // nothing new asked of a fresh caption session
    }

    @Test func captionModeAfterFaceToFaceGoesBackToTheDefault() throws {
        let session = FakeSession()
        try AudioRoute.configure(session, loudspeaker: true)
        try AudioRoute.configure(session, loudspeaker: false)
        #expect(session.allowCalls == [true, false])
        #expect(!session.allowHapticsAndSystemSoundsDuringRecording)
    }
}

@MainActor
struct SpeakerToggleTests {
    private func make() -> (FaceToFace, FakeOutput, FakeEngine, Captioner) {
        let defaults = UserDefaults(suiteName: "f2f-toggle-\(UUID().uuidString)")!
        defaults.set("zh", forKey: Prefs.targetLang)
        defaults.set("es", forKey: Prefs.sourceLang)
        let output = FakeOutput()
        let engine = FakeEngine()
        let captioner = Captioner(api: APIClient())
        let f2f = FaceToFace(captioner: captioner, player: SpeechPlayer(output: output), api: nil, defaults: defaults, engine: engine)
        return (f2f, output, engine, captioner)
    }

    private let a = FaceToFace.Sentence(id: "a", text: "Hola", language: "es")
    private let b = FaceToFace.Sentence(id: "b", text: "Adiós", language: "es")

    @Test func tappingThePlayingSentenceStopsItAndDoesntRestart() async throws {
        let (f2f, output, engine, captioner) = make()
        f2f.toggle(a)
        await waitUntil { output.scheduled.count == 1 }
        #expect(f2f.isPlaying(a))
        #expect(SpeakerButton.symbol(playing: f2f.isPlaying(a)) == "stop.fill")

        f2f.toggle(a)
        #expect(!f2f.isPlaying(a))
        #expect(f2f.playingID == nil)
        #expect(output.stops == 1)
        try await Task.sleep(for: .milliseconds(50))
        #expect(output.scheduled.count == 1) // nothing restarted
        #expect(engine.calls == ["Hola"])
        #expect(SpeakerButton.symbol(playing: f2f.isPlaying(a)) == "speaker.wave.2.fill")
        // Stopping ends the microphone mute after the usual tail.
        #expect(captioner.micMuted)
        await waitUntil { !captioner.micMuted }
        #expect(!captioner.micMuted)
    }

    @Test func tappingAnotherSentenceStopsTheFirstAndPlaysTheSecond() async {
        let (f2f, output, _, _) = make()
        f2f.toggle(a)
        await waitUntil { output.scheduled.count == 1 }
        f2f.toggle(b)
        #expect(output.stops == 1)
        #expect(!f2f.isPlaying(a))
        #expect(f2f.isPlaying(b))
        await waitUntil { output.scheduled.count == 2 }
        #expect(output.scheduled.last == Data("Adiós".utf8))
    }

    @Test func iconFollowsThePlayerUntilPlaybackEnds() async {
        let (f2f, output, _, _) = make()
        #expect(!f2f.isPlaying(a))
        f2f.toggle(a)
        #expect(f2f.isPlaying(a)) // at once, while the voice is still coming
        await waitUntil { output.scheduled.count == 1 }
        output.finish()
        await waitUntil { !f2f.isPlaying(a) }
        #expect(!f2f.isPlaying(a))
        #expect(SpeakerButton.symbol(playing: false) == "speaker.wave.2.fill")
    }
}

// MARK: - Full-screen tip (F2F-06)

@MainActor
struct FullScreenTipRuleTests {
    private let ready = FullScreenTipRule.Moment(faceToFace: true, holding: false, playing: false, chooserVisible: false, ownSentence: true)

    /// Feeds one "sentence finished" moment (outside #expect: it mutates).
    private func fire(_ rule: inout FullScreenTipRule, _ moment: FullScreenTipRule.Moment) -> Bool {
        rule.sentenceFinished(moment)
    }

    @Test func showsAfterTheFirstOwnSentenceFinishes() {
        var rule = FullScreenTipRule(displays: 0, finished: false)
        let shown = fire(&rule, ready)
        #expect(shown)
        #expect(rule.displays == 1)
    }

    @Test func neverAtTheWrongMoment() {
        var rule = FullScreenTipRule(displays: 0, finished: false)
        var moments: [FullScreenTipRule.Moment] = []
        var m = ready; m.faceToFace = false; moments.append(m) // caption mode
        m = ready; m.holding = true; moments.append(m)
        m = ready; m.playing = true; moments.append(m)
        m = ready; m.chooserVisible = true; moments.append(m) // never together with the mode chooser card
        m = ready; m.ownSentence = false; moments.append(m)
        let shown = moments.map { fire(&rule, $0) }
        #expect(shown == [false, false, false, false, false])
        #expect(rule.displays == 0)
    }

    @Test func stopsForGoodOnceFullScreenIsOpened() {
        var rule = FullScreenTipRule(displays: 1, finished: false)
        rule.fullScreenOpened()
        var next = FullScreenTipRule(displays: rule.displays, finished: rule.finished) // next launch
        let shown = fire(&next, ready)
        #expect(!shown)
    }

    @Test func stopsForGoodOnceDismissed() {
        var rule = FullScreenTipRule(displays: 1, finished: false)
        rule.dismissed()
        var next = FullScreenTipRule(displays: rule.displays, finished: rule.finished)
        let shown = fire(&next, ready)
        #expect(!shown)
    }

    @Test func onceperSessionAndThreeTimesAtMost() {
        var displays = 0
        var shown = 0
        for _ in 0..<5 { // five app sessions, several sentences each
            var rule = FullScreenTipRule(displays: displays, finished: false)
            for _ in 0..<4 where rule.sentenceFinished(ready) { shown += 1 }
            displays = rule.displays
        }
        #expect(shown == 3)
        #expect(displays == FullScreenTipRule.maxDisplays)
    }
}

@MainActor
struct FullScreenTipControllerTests {
    private func make(chooserShowing: Bool = false, faceToFace: Bool = true) -> (FaceToFace, FakeOutput, UserDefaults) {
        let defaults = UserDefaults(suiteName: "f2f-tip-\(UUID().uuidString)")!
        defaults.set("zh", forKey: Prefs.targetLang)
        defaults.set("es", forKey: Prefs.sourceLang)
        let output = FakeOutput()
        let captioner = Captioner(api: APIClient())
        if faceToFace {
            captioner.startForTesting(config: CaptionSettings(sourceLang: "auto", targetLang: "zh", terms: "", background: "").faceToFaceConfig(theirs: "es"))
        }
        let f2f = FaceToFace(captioner: captioner, player: SpeechPlayer(output: output), api: nil, defaults: defaults, engine: FakeEngine())
        f2f.chooserVisible = chooserShowing
        return (f2f, output, defaults)
    }

    private let mine = FaceToFace.Sentence(id: "row-5", text: "Hola", language: "es")

    private func playToEnd(_ f2f: FaceToFace, _ output: FakeOutput) async {
        let before = output.scheduled.count
        f2f.replay(mine)
        await waitUntil { output.scheduled.count > before }
        #expect(f2f.tipRowID == nil) // not while audio plays
        output.finish()
        await waitUntil { f2f.playingID == nil }
        try? await Task.sleep(for: .milliseconds(30))
    }

    @Test func appearsOnTheRowWhenItsSentenceFinishes() async {
        let (f2f, output, defaults) = make()
        #expect(f2f.tipRowID == nil) // never before
        await playToEnd(f2f, output)
        #expect(f2f.tipRowID == 5)
        #expect(defaults.integer(forKey: Prefs.fullScreenTipDisplays) == 1)
        // Playing again hides it; once per session: not back after that sentence.
        await playToEnd(f2f, output)
        #expect(f2f.tipRowID == nil)
        #expect(defaults.integer(forKey: Prefs.fullScreenTipDisplays) == 1)
    }

    @Test func notInCaptionMode() async {
        let (f2f, output, _) = make(faceToFace: false)
        await playToEnd(f2f, output)
        #expect(f2f.tipRowID == nil)
    }

    @Test func notWhileTheModeChooserIsShowing() async {
        let (f2f, output, _) = make(chooserShowing: true)
        await playToEnd(f2f, output)
        #expect(f2f.tipRowID == nil)
    }

    /// The button and the double tap both call `showFullScreen`.
    @Test func openingFullScreenEndsItForGood() async {
        let (f2f, output, defaults) = make()
        await playToEnd(f2f, output)
        f2f.showFullScreen(mine)
        #expect(f2f.tipRowID == nil)
        #expect(f2f.fullScreen == mine)
        #expect(defaults.bool(forKey: Prefs.fullScreenTipFinished))
    }

    @Test func dismissingEndsItForGood() async {
        let (f2f, output, defaults) = make()
        await playToEnd(f2f, output)
        f2f.dismissTip()
        #expect(f2f.tipRowID == nil)
        #expect(defaults.bool(forKey: Prefs.fullScreenTipFinished))
    }
}

// MARK: - Talk bar wording (F2F-04): it says things aloud, it doesn't "talk"

@MainActor
struct TalkBarLabelTests {
    // The test host runs in English.
    @Test func idleKnownLanguage() {
        let label = TalkBarLabel.make(.idle, cancelled: false, theirLanguage: "Spanish")
        #expect(label == TalkBarLabel(title: "Hold and Speak", subtitle: "Release to say it aloud in Spanish", icon: "megaphone.fill"))
    }

    @Test func idleLanguageUnknown() {
        let label = TalkBarLabel.make(.idle, cancelled: false, theirLanguage: nil)
        #expect(label == TalkBarLabel(title: "Hold and Speak", subtitle: "Release to say it aloud", icon: "megaphone.fill"))
    }

    @Test func holding() {
        #expect(TalkBarLabel.make(.holding, cancelled: false, theirLanguage: "Spanish")
            == TalkBarLabel(title: "Listening…", subtitle: "Release to say it in Spanish", icon: "megaphone.fill"))
        #expect(TalkBarLabel.make(.holding, cancelled: false, theirLanguage: nil)
            == TalkBarLabel(title: "Listening…", subtitle: "Release to say it", icon: "megaphone.fill"))
    }

    @Test func otherStatesDontDependOnTheLanguage() {
        for language in ["Spanish", nil] as [String?] {
            #expect(TalkBarLabel.make(.cancelArmed, cancelled: false, theirLanguage: language)
                == TalkBarLabel(title: "Release to Cancel", subtitle: nil, icon: "xmark"))
            #expect(TalkBarLabel.make(.idle, cancelled: true, theirLanguage: language)
                == TalkBarLabel(title: "Cancelled", subtitle: nil, icon: "xmark"))
            #expect(TalkBarLabel.make(.preparing, cancelled: false, theirLanguage: language)
                == TalkBarLabel(title: "Preparing…", subtitle: nil, icon: "waveform"))
            #expect(TalkBarLabel.make(.speaking, cancelled: false, theirLanguage: language)
                == TalkBarLabel(title: "Saying It Aloud…", subtitle: nil, icon: "waveform"))
        }
    }

    /// The bar's icon is never the microphone, and never the rows' replay speaker.
    @Test func iconsSayOutputNotInput() {
        let states: [FaceToFace.TalkState] = [.idle, .holding, .cancelArmed, .preparing, .speaking]
        let icons = states.map { TalkBarLabel.make($0, cancelled: false, theirLanguage: nil).icon }
        #expect(!icons.contains("mic.fill"))
        #expect(!icons.contains(SpeakerButton.symbol(playing: false)))
        #expect(!icons.contains(SpeakerButton.symbol(playing: true)))
    }

    private static let languages = ["ar", "de", "es", "fr", "hi", "id", "it", "ja", "ko", "pt-BR", "ru", "tr", "vi", "zh-Hans", "zh-Hant"]
    private static let barStrings = [
        "Hold and Speak", "Release to say it aloud in %@", "Release to say it aloud", "Listening…",
        "Release to say it in %@", "Release to say it", "Saying It Aloud…", "Release to Cancel", "Cancelled", "Preparing…",
        "Hold the bar while you speak. When you let go, it’s read aloud to them in their language.",
        "Hold the bar while you speak to have it read aloud. Their replies appear here.",
    ]

    private func bundle(_ language: String) throws -> Bundle {
        let app = Bundle(for: Captioner.self)
        let path = try #require(app.path(forResource: language, ofType: "lproj"), "no \(language).lproj")
        return try #require(Bundle(path: path))
    }

    @Test func everyBarStringIsTranslatedInEveryLanguage() throws {
        for language in Self.languages {
            let b = try bundle(language)
            for key in Self.barStrings {
                let value = b.localizedString(forKey: key, value: "∅", table: nil)
                #expect(value != "∅", "\(language) is missing \(key)")
                #expect(value.components(separatedBy: "%@").count == key.components(separatedBy: "%@").count, "\(language): \(key)")
            }
        }
    }

    @Test func noLeftoverHoldToTalk() throws {
        for language in Self.languages + ["en"] {
            guard let path = Bundle(for: Captioner.self).path(forResource: language, ofType: "lproj"), let b = Bundle(path: path) else { continue }
            for key in ["Hold to Talk", "Listening… Release to Speak", "Speaking…"] {
                #expect(b.localizedString(forKey: key, value: "∅", table: nil) == "∅", "\(language) still has \(key)")
            }
        }
    }

    /// Russian, Korean and Arabic put the language after a colon instead of
    /// a form that would need declining or a particle.
    @Test func inflectedLanguagesUseTheColonForm() throws {
        for language in ["ru", "ko", "ar"] {
            let b = try bundle(language)
            for key in ["Release to say it aloud in %@", "Release to say it in %@"] {
                #expect(b.localizedString(forKey: key, value: "∅", table: nil).hasSuffix(": %@"), "\(language): \(key)")
            }
        }
    }
}

// MARK: - Owner bug 2026-12-06: changing their language mid-session left the bar stuck

@MainActor
struct LanguageChangeTests {
    private let settings = CaptionSettings(sourceLang: "auto", targetLang: "zh", terms: "", background: "")

    private func make(their: String) -> (FaceToFace, FakeOutput, FakeEngine, Captioner, UserDefaults) {
        let defaults = UserDefaults(suiteName: "f2f-lang-\(UUID().uuidString)")!
        defaults.set("zh", forKey: Prefs.targetLang)
        defaults.set(their, forKey: Prefs.sourceLang)
        let output = FakeOutput()
        let engine = FakeEngine()
        let captioner = Captioner(api: APIClient())
        captioner.startForTesting(config: settings.faceToFaceConfig(theirs: their))
        let f2f = FaceToFace(captioner: captioner, player: SpeechPlayer(output: output), api: nil, defaults: defaults, engine: engine)
        f2f.firstSoundTimeout = .milliseconds(400)
        f2f.releaseTimeout = .milliseconds(600)
        return (f2f, output, engine, captioner, defaults)
    }

    private func send(_ captioner: Captioner, _ event: Captioner.StreamEvent) {
        captioner.onStreamEvent?(event)
    }

    /// A full hold: press, words (and their translation if `into` is set), release, markers back.
    private func hold(_ f2f: FaceToFace, _ captioner: Captioner, say words: String,
                      translation: String? = nil, into language: String? = nil, release: Bool = true) async {
        f2f.press()
        let open = captioner.lastMarkerForTesting
        for _ in 0..<4 { captioner.feedForTesting(Data(count: 3200)) }
        send(captioner, .marker(open))
        if let language {
            send(captioner, .tokens([spoken(words, "zh")]))
            send(captioner, .tokens([translated(translation ?? "", into: language, from: "zh")]))
        } else {
            send(captioner, .tokens([SonioxToken(text: words, isFinal: true, translationStatus: "none", language: "zh")]))
        }
        try? await Task.sleep(for: .milliseconds(350))
        guard release else { return }
        f2f.release(inside: true)
        for _ in 0..<3 { captioner.feedForTesting(Data(count: 3200)) }
        try? await Task.sleep(for: .milliseconds(30))
        send(captioner, .marker(captioner.lastMarkerForTesting))
    }

    /// The owner's sequence: Auto → speak → pick language A (its voice stalls)
    /// → switch to Japanese → hold and speak → must be spoken in Japanese.
    @Test func autoThenPickThenSwitchSpeaksTheNewLanguage() async throws {
        let (f2f, output, engine, captioner, _) = make(their: Language.auto)
        engine.hangs = ["eu"] // the "strange" language: its voice never comes

        await hold(f2f, captioner, say: "请问")
        await waitUntil { f2f.pendingPick != nil }
        let pick = try #require(f2f.pendingPick)
        #expect(!pick.audio.isEmpty) // the hold's audio, to send again

        f2f.pick("eu")
        #expect(f2f.talk == .preparing)
        // The re-sent words come back translated between the replay markers.
        let close = captioner.lastMarkerForTesting
        send(captioner, .marker(close - 1))
        send(captioner, .tokens([spoken("请问", "zh"), translated("Barkatu", into: "eu", from: "zh")]))
        send(captioner, .marker(close))
        #expect(engine.languages.last == "eu")
        #expect(f2f.talk == .preparing) // stalled voice

        f2f.setTheirLanguage("ja", settings: settings)
        #expect(f2f.talk == .idle)
        #expect(f2f.playingID == nil)

        await hold(f2f, captioner, say: "你好", translation: "こんにちは", into: "ja")
        await waitUntil { output.scheduled.contains(Data("こんにちは".utf8)) }
        #expect(engine.languages.last == "ja")
        #expect(output.scheduled.last == Data("こんにちは".utf8))
        output.finish()
        await waitUntil { f2f.talk == .idle }
        #expect(f2f.talk == .idle)
    }

    @Test func changeWhilePreparingFreesTheBar() async {
        let (f2f, _, engine, captioner, _) = make(their: "es")
        engine.hangs = ["es"]
        await hold(f2f, captioner, say: "你好", translation: "Hola", into: "es")
        #expect(f2f.talk == .preparing)
        f2f.setTheirLanguage("fr", settings: settings)
        #expect(f2f.talk == .idle)
        #expect(f2f.playingID == nil)
    }

    @Test func changeWhileSpeakingStopsIt() async {
        let (f2f, output, _, captioner, _) = make(their: "es")
        await hold(f2f, captioner, say: "你好", translation: "Hola", into: "es")
        await waitUntil { f2f.talk == .speaking }
        #expect(f2f.talk == .speaking)
        f2f.setTheirLanguage("fr", settings: settings)
        #expect(f2f.talk == .idle)
        #expect(f2f.playingID == nil)
        #expect(output.stops >= 1)
        #expect(f2f.notice == nil) // a deliberate change isn't a failure
    }

    @Test func changeDuringAHoldDropsIt() async {
        let (f2f, _, engine, captioner, _) = make(their: "es")
        await hold(f2f, captioner, say: "你好", translation: "Hola", into: "es", release: false)
        f2f.setTheirLanguage("fr", settings: settings)
        #expect(f2f.talk == .idle)
        f2f.release(inside: true) // the finger lifts later: ignored
        try? await Task.sleep(for: .milliseconds(50))
        #expect(engine.calls.isEmpty)
        #expect(f2f.talk == .idle)
        // The next hold works, in the new language.
        await hold(f2f, captioner, say: "谢谢", translation: "Merci", into: "fr")
        await waitUntil { engine.languages.contains("fr") }
        #expect(engine.languages == ["fr"])
    }

    @Test func unsupportedFirstLanguageThenASupportedOne() async {
        let (f2f, output, engine, captioner, defaults) = make(their: "eu")
        engine.hangs = ["eu"]
        await hold(f2f, captioner, say: "你好", translation: "Kaixo", into: "eu")
        captioner.onTwoWayUnsupported?("Two way translation between zh and eu is not supported.")
        #expect(f2f.talk == .idle)
        #expect(f2f.theirLanguage == Language.auto)
        #expect(defaults.string(forKey: Prefs.sourceLang) == "eu")
        f2f.setTheirLanguage("ja", settings: settings)
        await hold(f2f, captioner, say: "你好", translation: "こんにちは", into: "ja")
        await waitUntil { output.scheduled.contains(Data("こんにちは".utf8)) }
        #expect(engine.languages.last == "ja")
    }

    /// Safety net: the voice never comes → bar back to idle with a notice;
    /// pressing again works.
    @Test func noSoundInTimeGivesUpAndFreesTheBar() async {
        let (f2f, output, engine, captioner, _) = make(their: "es")
        engine.hangs = ["es"]
        await hold(f2f, captioner, say: "你好", translation: "Hola", into: "es")
        #expect(f2f.talk == .preparing)
        await waitUntil { f2f.talk == .idle }
        #expect(f2f.talk == .idle)
        #expect(f2f.notice != nil)
        #expect(f2f.playingID == nil)
        engine.hangs = []
        await hold(f2f, captioner, say: "谢谢", translation: "Gracias", into: "es")
        await waitUntil { output.scheduled.contains(Data("Gracias".utf8)) }
        #expect(output.scheduled.contains(Data("Gracias".utf8)))
    }

    /// Safety net, first half: no closing marker / translation in time →
    /// speak what there is, or free the bar.
    @Test func noTranslationInTimeStillFreesTheBar() async {
        let (f2f, _, engine, captioner, _) = make(their: "es")
        f2f.press()
        send(captioner, .marker(captioner.lastMarkerForTesting))
        send(captioner, .tokens([spoken("你好", "zh")])) // translation never comes
        try? await Task.sleep(for: .milliseconds(350))
        f2f.release(inside: true) // closing marker never comes back either
        #expect(f2f.talk == .preparing)
        await waitUntil { f2f.talk == .idle }
        #expect(f2f.talk == .idle)
        #expect(engine.calls.isEmpty)
    }

    @Test func playingAnotherSentenceWhilePreparingDoesntStick() async {
        let (f2f, output, engine, captioner, _) = make(their: "es")
        engine.hangs = ["es"]
        await hold(f2f, captioner, say: "你好", translation: "Hola", into: "es")
        engine.hangs = []
        f2f.replay(.init(id: "row-9", text: "Adiós", language: "fr"))
        #expect(f2f.talk == .idle)
        await waitUntil { output.scheduled.count == 1 }
        #expect(output.scheduled == [Data("Adiós".utf8)])
    }
}

@MainActor
struct SpeechEngineSafetyTests {
    /// No sound from the primary in time (no key, slow network): the backup speaks.
    @Test func fallbackSwitchesWhenThePrimaryStalls() async throws {
        let primary = FakeEngine()
        primary.hangs = ["ja"]
        let backup = FakeEngine()
        let engine = FallbackSpeechEngine(primary: primary, backup: backup)
        engine.primaryTimeout = .milliseconds(200)
        var got = Data()
        for try await chunk in engine.synthesize("こんにちは", language: "ja") { got.append(chunk) }
        #expect(got == Data("こんにちは".utf8))
        #expect(backup.languages == ["ja"])
    }

    /// A language without an installed voice still ends (default voice or an
    /// error), never hangs.
    @Test func unknownVoiceEndsInTime() async {
        let engine = SystemSpeechEngine()
        var ended = false
        let start = Date()
        let consumer = Task {
            do { for try await _ in engine.synthesize("test", language: "xx") {} } catch {}
            ended = true
        }
        for _ in 0..<80 where !ended { try? await Task.sleep(for: .milliseconds(100)) }
        consumer.cancel()
        #expect(ended)
        #expect(Date().timeIntervalSince(start) < 8)
    }

    /// One synthesizer per sentence: cancelling one sentence no longer cuts
    /// off another being rendered at the same time.
    @Test func cancellingOneSentenceDoesntStopAnother() async {
        let engine = SystemSpeechEngine()
        let long = engine.synthesize("Esta es una frase bastante larga para que tarde un poco en generarse.", language: "es")
        let other = engine.synthesize("Hola, ¿dónde está la estación?", language: "es")
        let cancelled = Task { for try await _ in long {} }
        cancelled.cancel()
        var bytes = 0
        var ended = false
        let consumer = Task {
            do { for try await chunk in other { bytes += chunk.count } } catch {}
            ended = true
        }
        for _ in 0..<80 where !ended { try? await Task.sleep(for: .milliseconds(100)) }
        consumer.cancel()
        #expect(ended)
        #expect(bytes > 0)
    }
}

// MARK: - 2.0.1: system voice by default, Soniox TTS key never requested in Release

struct SpeechEngineChoiceTests {
    @Test func releaseUsesTheSystemVoiceWhateverWasSaved() {
        #expect(AppConfig.defaultSpeechEngine == .system)
        #expect(FaceToFace.engineKind(choice: nil, debugBuild: false) == .system)
        // A Debug build on the same phone may have saved "soniox": Release ignores it,
        // so it never asks /api/tts-key.
        #expect(FaceToFace.engineKind(choice: "soniox", debugBuild: false) == .system)
    }

    @Test func debugHonoursTheSettingsSwitch() {
        #expect(FaceToFace.engineKind(choice: nil, debugBuild: true) == .system)
        #expect(FaceToFace.engineKind(choice: "soniox", debugBuild: true) == .soniox)
        #expect(FaceToFace.engineKind(choice: "bogus", debugBuild: true) == .system)
    }
}

private final class FixtureToken {}
