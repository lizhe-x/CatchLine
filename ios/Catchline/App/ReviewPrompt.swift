import Foundation

/// When to ask iOS for its App Store rating prompt (docs/marketing/plan.md 4.6).
///
/// Only the system prompt is used — no custom dialog, no "do you like it?"
/// pre-question, nothing offered in return. iOS decides whether it actually
/// shows (at most 3 times per 365 days per user).
///
/// A session counts when the user taps Stop after at least
/// `minCaptionSeconds` of live captions. After `minSessions` of those, the
/// prompt is requested at the end of the next counting session, at most once
/// per app version, and never while something else needs the screen
/// (capturing, paywall, an error, out of time).
struct ReviewPrompt {
    static let minCaptionSeconds: TimeInterval = 120
    static let minSessions = 3

    enum Keys {
        static let sessions = "reviewPrompt.goodSessions"
        static let promptedVersion = "reviewPrompt.promptedVersion"
    }

    /// What the screen looked like right after a session ended.
    struct Context {
        /// The user tapped Stop (not an error, quota cut-off or interruption).
        var stoppedByUser: Bool
        /// Time the stream was live this session.
        var captionSeconds: TimeInterval
        /// The session produced at least one caption.
        var hasCaptions: Bool
        /// Something else is going on: capturing again, paywall or another
        /// sheet open, an error message, or no time left.
        var busy: Bool
    }

    private let defaults: UserDefaults
    let version: String

    init(defaults: UserDefaults = .standard, version: String = ReviewPrompt.appVersion) {
        self.defaults = defaults
        self.version = version
    }

    static var appVersion: String {
        Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "0"
    }

    var goodSessions: Int { defaults.integer(forKey: Keys.sessions) }
    var promptedVersion: String? { defaults.string(forKey: Keys.promptedVersion) }

    static func counts(_ context: Context) -> Bool {
        context.stoppedByUser && context.hasCaptions && context.captionSeconds >= minCaptionSeconds
    }

    /// Records a finished session. Returns whether it counted.
    @discardableResult
    func recordSession(_ context: Context) -> Bool {
        guard Self.counts(context) else { return false }
        defaults.set(goodSessions + 1, forKey: Keys.sessions)
        return true
    }

    /// Whether to request the system prompt now, for a session just recorded.
    func shouldRequest(_ context: Context) -> Bool {
        Self.counts(context)
            && !context.busy
            && goodSessions >= Self.minSessions
            && promptedVersion != version
    }

    func markRequested() {
        defaults.set(version, forKey: Keys.promptedVersion)
    }
}
