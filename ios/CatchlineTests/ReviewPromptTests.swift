import Foundation
import Testing
@testable import Catchline

struct ReviewPromptTests {
    private func freshDefaults() -> UserDefaults {
        let name = "ReviewPromptTests.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: name)!
        defaults.removePersistentDomain(forName: name)
        return defaults
    }

    private func good(busy: Bool = false) -> ReviewPrompt.Context {
        .init(stoppedByUser: true, captionSeconds: 150, hasCaptions: true, busy: busy)
    }

    /// Records `count` good sessions; returns whether the last one asks.
    private func run(_ prompt: ReviewPrompt, _ count: Int) -> Bool {
        var asked = false
        for _ in 0..<count {
            prompt.recordSession(good())
            asked = prompt.shouldRequest(good())
            if asked { prompt.markRequested() }
        }
        return asked
    }

    @Test func asksOnTheThirdGoodSession() {
        let prompt = ReviewPrompt(defaults: freshDefaults(), version: "1.1")
        #expect(!run(prompt, 2))
        #expect(prompt.goodSessions == 2)
        #expect(run(prompt, 1))
        #expect(prompt.promptedVersion == "1.1")
    }

    @Test func atMostOncePerVersion() {
        let defaults = freshDefaults()
        let prompt = ReviewPrompt(defaults: defaults, version: "1.1")
        #expect(run(prompt, 3))
        #expect(!run(prompt, 1))
        #expect(!run(prompt, 5))
        // A new version may ask again, at its first good session.
        let next = ReviewPrompt(defaults: defaults, version: "1.2")
        #expect(run(next, 1))
        #expect(!run(next, 1))
    }

    @Test func shortSessionsDontCount() {
        let prompt = ReviewPrompt(defaults: freshDefaults(), version: "1.1")
        let short = ReviewPrompt.Context(stoppedByUser: true, captionSeconds: 119, hasCaptions: true, busy: false)
        for _ in 0..<5 {
            #expect(!prompt.recordSession(short))
            #expect(!prompt.shouldRequest(short))
        }
        #expect(prompt.goodSessions == 0)
        // Exactly two minutes counts.
        let twoMinutes = ReviewPrompt.Context(stoppedByUser: true, captionSeconds: 120, hasCaptions: true, busy: false)
        #expect(prompt.recordSession(twoMinutes))
    }

    @Test func onlySessionsTheUserStopped() {
        let prompt = ReviewPrompt(defaults: freshDefaults(), version: "1.1")
        // Ended by an error or by running out of time.
        let cutOff = ReviewPrompt.Context(stoppedByUser: false, captionSeconds: 600, hasCaptions: true, busy: false)
        for _ in 0..<5 { prompt.recordSession(cutOff) }
        #expect(prompt.goodSessions == 0)
        #expect(!prompt.shouldRequest(cutOff))
    }

    @Test func sessionsWithoutCaptionsDontCount() {
        let prompt = ReviewPrompt(defaults: freshDefaults(), version: "1.1")
        let empty = ReviewPrompt.Context(stoppedByUser: true, captionSeconds: 600, hasCaptions: false, busy: false)
        for _ in 0..<5 { prompt.recordSession(empty) }
        #expect(prompt.goodSessions == 0)
    }

    @Test func neverWhileBusy() {
        // Capturing again, paywall, error or out of time: the session still
        // counts, but the prompt waits for a later good session.
        let prompt = ReviewPrompt(defaults: freshDefaults(), version: "1.1")
        #expect(!run(prompt, 2))
        prompt.recordSession(good(busy: true))
        #expect(!prompt.shouldRequest(good(busy: true)))
        #expect(prompt.promptedVersion == nil)
        #expect(prompt.goodSessions == 3)
        #expect(run(prompt, 1))
    }

    @Test func thresholds() {
        #expect(ReviewPrompt.minCaptionSeconds == 120)
        #expect(ReviewPrompt.minSessions == 3)
    }
}
