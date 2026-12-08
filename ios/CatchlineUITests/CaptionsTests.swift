import XCTest

/// Captions mode: someone else talks, the phone shows captions + translation
/// into 中文. Row rule (build 9): translated speech shows the translation big
/// and the original small; "…" stands in until the translation starts; the
/// original never jumps from big to small; speech already in 中文 is big with
/// no small line; nothing is left as "…" after Stop.
final class CaptionsTests: SelfTestCase {
    private func startCaptions(cues: [Cue], seed extra: [String: Any] = [:]) {
        launch(seed: Self.baseSeed.merging(extra) { $1 }, cues: cues)
        let start = expectVisible("start", timeout: 15, "Start button")
        expectVisible("emptyState.captions", timeout: 2, "captions empty state")
        snap("ready")
        start.tap()
        waitForEvent("ws.open", timeout: 15)
    }

    private func stopAndCheck() {
        element("stop").tap()
        waitForEvent("captions.stopped", timeout: 10)
        Thread.sleep(forTimeInterval: 0.5)
        let after = captions()
        XCTAssertEqual(after.placeholders, 0, "a “…” is left after Stop: \(after.lines.map(\.text))")
        XCTAssertTrue(element("export").waitForExistence(timeout: 3), "Export button after stopping")
        snap("stopped")
    }

    func testSpanishIntoChinese() throws {
        startCaptions(cues: [Cue(on: "audio.start", delay: 1.5, clip: "es_talk")])
        let onset = clipEvent("clip.onset", "es_talk", timeout: 10)
        let onsetT = onset?["t"] as? Double ?? Self.nowMs()
        // Sample the lines while it's said and a few seconds after.
        let clip = Clip.named("es_talk")
        var samples = sampleCaptions(untilMs: onsetT + clip.endMs / 2)
        snap("speaking")
        samples += sampleCaptions(untilMs: onsetT + clip.endMs + 4000)
        attach(samples, name: "caption-samples")
        snap("translated")

        let last = samples.last ?? captions()
        XCTAssertTrue(last.big.contains(where: Script.hasCJK), "no Chinese translation as a big line: \(last.lines.map(\.text))")
        XCTAssertTrue(last.small.contains(where: Script.isLatin), "no Spanish original as a small line: \(last.lines.map(\.text))")
        // Never a size flip: Spanish speech is never the big line.
        let flips = samples.flatMap { s in s.big.filter(Script.isLatin).map { "\(Int(s.t - onsetT)) ms: \($0)" } }
        XCTAssertTrue(flips.isEmpty, "the Spanish original was shown as the big line: \(flips.prefix(5))")
        log("test.observed", ["placeholder_seen": samples.contains { $0.placeholders > 0 }])
        stopAndCheck()
    }

    func testChineseSpeech() throws {
        startCaptions(cues: [
            Cue(on: "audio.start", delay: 1.0, clip: "zh_talk"),
            Cue(on: "clip.end", n: 1, delay: 1.5, clip: "mixed_zh_en"),
        ])
        let onset = clipEvent("clip.onset", "zh_talk", timeout: 10)
        let onsetT = onset?["t"] as? Double ?? Self.nowMs()
        let samples = sampleCaptions(untilMs: onsetT + Clip.named("zh_talk").endMs + 1400)
        attach(samples, name: "caption-samples-zh")
        snap("chinese")
        let last = samples.last ?? captions()
        XCTAssertTrue(last.big.contains(where: Script.hasCJK), "Chinese speech not shown big: \(last.lines.map(\.text))")
        let smallLines = samples.flatMap(\.small)
        XCTAssertTrue(smallLines.isEmpty, "Chinese into Chinese shouldn't have a small line: \(smallLines.prefix(3))")

        // The mixed line (Chinese with English words): screenshot only.
        let mixed = clipEvent("clip.end", "mixed_zh_en", timeout: 20)
        wait(untilMs: (mixed?["t"] as? Double ?? Self.nowMs()) + 3500)
        snap("mixed-language")
        stopAndCheck()
    }

    func testLecture() throws {
        startCaptions(cues: [Cue(on: "audio.start", delay: 1.0, clip: "en_lecture")])
        let onset = clipEvent("clip.onset", "en_lecture", timeout: 10)
        let onsetT = onset?["t"] as? Double ?? Self.nowMs()
        wait(untilMs: onsetT + 28_000)
        snap("lecture-28s")

        // Newest on top: the English lines appear in reverse lecture order.
        let lecture = Clip.named("en_lecture").text.lowercased()
        let positions: [Int] = captions().small.compactMap { line in
            let words = line.lowercased().split(separator: " ").prefix(4).joined(separator: " ")
            guard words.count >= 8, let range = lecture.range(of: words) else { return nil }
            return lecture.distance(from: lecture.startIndex, to: range.lowerBound)
        }
        log("test.observed", ["order": positions])
        XCTAssertGreaterThanOrEqual(positions.count, 2, "couldn't find the lecture's lines on screen")
        XCTAssertEqual(positions, positions.sorted(by: >), "rows aren't newest-first: \(positions)")

        // Scrolling into older lines stops following and offers "Jump to Latest".
        app.scrollViews.firstMatch.swipeUp()
        let jump = expectVisible("jumpToLatest", timeout: 4, "Jump to Latest")
        snap("scrolled-jump-to-latest")
        jump.tap()
        XCTAssertTrue(waitGone(jump, timeout: 4), "Jump to Latest didn't go away")
        snap("back-to-latest")

        let end = clipEvent("clip.end", "en_lecture", timeout: 30)
        wait(untilMs: (end?["t"] as? Double ?? Self.nowMs()) + 4000)
        snap("lecture-done")
        stopAndCheck()
    }
}
