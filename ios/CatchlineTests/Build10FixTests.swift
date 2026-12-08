import Foundation
import Testing
@testable import Catchline

// Build 10: fixes for what the self-test found (blank list row, phantom
// caption from a finalize over silence, early wrong language lock).

private func waitFor(_ condition: @MainActor () -> Bool) async {
    for _ in 0..<200 where !condition() { try? await Task.sleep(for: .milliseconds(10)) }
}

private func finalizes(_ items: [Outgoing]) -> [Int] {
    items.compactMap { if case let .finalize(id) = $0 { id } else { nil } }
}

@MainActor
struct LanguageListRowTests {
    /// The quick picker has no selection (""): it must not become a row.
    @Test func noBlankRowForAnEmptySelection() {
        let list = RecentLanguages.shortList(recent: "es", myLanguage: "zh", current: "")
        #expect(!list.contains(""))
        #expect(list.allSatisfy { Language.sonioxCodes.contains($0) })
    }

    @Test func unknownCodesNeverBecomeRows() {
        #expect(!RecentLanguages.shortList(recent: "", myLanguage: "zh", current: "xx").contains("xx"))
        #expect(!RecentLanguages.shortList(recent: "", myLanguage: "zh", current: Language.auto).contains(Language.auto))
        #expect(RecentLanguages.decode("es,,xx, fr ,es,auto") == ["es", "fr"])
        let quick = RecentLanguages.quickChoices(recent: ",es,,zz", myLanguage: "zh")
        #expect(quick.allSatisfy { Language.sonioxCodes.contains($0) })
        #expect(Set(quick).count == quick.count)
    }

    /// The sheet's current pick still shows (ticked) when it's further down.
    @Test func aRealCurrentPickStillShows() {
        let list = RecentLanguages.shortList(recent: "", myLanguage: "zh", current: "sw", count: 2)
        #expect(list.last == "sw")
    }
}

@MainActor
struct WindowAtStreamStartTests {
    /// The window's opening is the stream start: no finalize ahead of (or
    /// right with) the first audio.
    @Test func coldWindowSendsNoOpeningFinalize() {
        var line = HoldbackLine(holdbackBytes: HoldbackLine.faceToFaceHoldback, trailingBytes: HoldbackLine.faceToFaceTrailing)
        line.openAtStreamStart()
        var out: [Outgoing] = []
        for n in 1...5 { out += line.push(Data(repeating: UInt8(n), count: 3200)) }
        #expect(finalizes(out).isEmpty)
        out += line.close(id: 9)
        for n in 6...7 { out += line.push(Data(repeating: UInt8(n), count: 3200)) }
        #expect(finalizes(out) == [9]) // only the closing one
        #expect(line.takeWindow().count == 7) // every chunk from the first is in the window
    }

    @Test func droppingTheWindowSendsNoFinalizeAtAll() {
        var line = HoldbackLine(holdbackBytes: HoldbackLine.faceToFaceHoldback, trailingBytes: HoldbackLine.faceToFaceTrailing)
        line.openAtStreamStart()
        var out: [Outgoing] = []
        for n in 1...3 { out += line.push(Data(repeating: UInt8(n), count: 3200)) }
        out += line.dropWindow()
        out += line.push(Data(repeating: 9, count: 3200))
        #expect(finalizes(out).isEmpty)
        #expect(out.filter { $0.audioBytes > 0 }.count == 3) // held audio still goes out (the 4th is held back)
        #expect(line.takeWindow().isEmpty)
    }

    /// End to end through FaceToFace + Captioner's pump (no network): a tap
    /// that starts an Auto session sends no finalize at all.
    @Test func coldTapSendsNoFinalize() async {
        let rig = ColdStartRig(their: Language.auto)
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning }
        for _ in 0..<3 { rig.captioner.feedForTesting(Data(count: 3200)) }
        rig.f2f.release(inside: true) // a tap
        for _ in 0..<5 { rig.captioner.feedForTesting(Data(count: 3200)) }
        await waitFor { rig.captioner.pendingForTesting.filter { $0.audioBytes > 0 }.count >= 4 }
        try? await Task.sleep(for: .milliseconds(50))
        #expect(finalizes(rig.captioner.pendingForTesting).isEmpty)
        #expect(rig.captioner.isRunning) // still listening
    }

    /// A tap whose lift is handled late (the main thread was busy starting
    /// the microphone) is still a tap: timed by the touches, not by when
    /// they were handled. No finalize, no "which language?" over silence.
    @Test func lateHandledColdTapIsStillATap() async {
        let rig = ColdStartRig(their: Language.auto)
        let touched = Date.now
        rig.f2f.press(at: touched)
        await waitFor { rig.captioner.isRunning }
        for _ in 0..<3 { rig.captioner.feedForTesting(Data(count: 3200)) }
        try? await Task.sleep(for: .milliseconds(350)) // handled 0.35 s+ after the touch…
        rig.f2f.release(inside: true, at: touched.addingTimeInterval(0.08)) // …of an 80 ms tap
        for _ in 0..<5 { rig.captioner.feedForTesting(Data(count: 3200)) }
        await waitFor { rig.captioner.pendingForTesting.filter { $0.audioBytes > 0 }.count >= 4 }
        try? await Task.sleep(for: .milliseconds(50))
        #expect(finalizes(rig.captioner.pendingForTesting).isEmpty)
        #expect(rig.f2f.talk == .idle)
        #expect(rig.captioner.isRunning)
    }

    /// A cold hold: audio first, one finalize — the closing one — and the
    /// words in the window are still spoken once.
    @Test func coldHoldSendsOnlyTheClosingFinalize() async {
        let rig = ColdStartRig()
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning }
        for _ in 0..<6 { rig.captioner.feedForTesting(Data(count: 3200)) }
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: true)
        for _ in 0..<4 { rig.captioner.feedForTesting(Data(count: 3200)) }
        await waitFor { !finalizes(rig.captioner.pendingForTesting).isEmpty }
        let pending = rig.captioner.pendingForTesting
        #expect(finalizes(pending) == [rig.captioner.lastMarkerForTesting])
        if case .finalize = pending.first { Issue.record("a finalize went ahead of the first audio") }
        rig.answerWindow("你好", "Hola", into: "es")
        await waitFor { !rig.output.scheduled.isEmpty }
        #expect(rig.engine.calls == ["Hola"])
    }

    /// A press while already listening keeps the F2F-04 markers: an opening
    /// finalize (0.3 s pre-roll) and a closing one.
    @Test func warmHoldStillUsesBothMarkers() async {
        let rig = ColdStartRig()
        rig.f2f.press()
        await waitFor { rig.captioner.isRunning }
        rig.f2f.release(inside: true) // tap: just listen
        for _ in 0..<4 { rig.captioner.feedForTesting(Data(count: 3200)) }
        rig.f2f.press() // warm
        for _ in 0..<6 { rig.captioner.feedForTesting(Data(count: 3200)) }
        try? await Task.sleep(for: .milliseconds(350))
        rig.f2f.release(inside: true)
        for _ in 0..<4 { rig.captioner.feedForTesting(Data(count: 3200)) }
        await waitFor { finalizes(rig.captioner.pendingForTesting).count == 2 }
        #expect(finalizes(rig.captioner.pendingForTesting).count == 2)
    }
}

@MainActor
struct DetectionSwitchTests {
    private let end = SonioxToken(text: "<end>", isFinal: true, translationStatus: nil)

    private func say(_ rig: ColdStartRig, _ text: String, _ language: String) {
        rig.send(.tokens([SonioxToken(text: text, isFinal: true, translationStatus: "original", language: language), end]))
    }

    /// Auto locked English from a mis-heard start; two Spanish sentences
    /// later the session is zh↔es. The setting stays Auto.
    @Test func aWrongLockSwitchesAfterTwoSentences() async {
        let rig = ColdStartRig(their: Language.auto)
        await rig.f2f.startListening()
        say(rig, "Narrow. Cigar. Rectal.", "en")
        #expect(rig.f2f.detectedTheirLanguage == "en")
        #expect(rig.captioner.config?.translation == .init(languageA: "zh", languageB: "en"))
        say(rig, "Siga recto dos calles.", "es")
        #expect(rig.f2f.detectedTheirLanguage == "en")
        say(rig, "La estación está al lado.", "es")
        #expect(rig.f2f.detectedTheirLanguage == "es")
        #expect(rig.captioner.config?.translation == .init(languageA: "zh", languageB: "es"))
        #expect(rig.defaults.string(forKey: Prefs.sourceLang) == Language.auto)
    }

    /// A language picked by hand is never switched by detection.
    @Test func aPickedLanguageNeverSwitches() async {
        let rig = ColdStartRig(their: "es")
        await rig.f2f.startListening()
        say(rig, "Sure, go straight on please.", "en")
        say(rig, "Then turn left at the park.", "en")
        #expect(rig.f2f.theirLanguage == "es")
        #expect(rig.captioner.config?.translation == .init(languageA: "zh", languageB: "es"))
    }

    @Test func noLockBeforeASentenceEnds() async {
        let rig = ColdStartRig(their: Language.auto)
        await rig.f2f.startListening()
        rig.send(.tokens([SonioxToken(text: "Claro, siga recto dos calles", isFinal: true, translationStatus: "original", language: "es")]))
        #expect(rig.f2f.detectedTheirLanguage == nil)
        rig.send(.tokens([end]))
        #expect(rig.f2f.detectedTheirLanguage == "es")
    }
}
