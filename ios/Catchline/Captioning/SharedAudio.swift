@preconcurrency import AVFoundation
import Foundation

/// Where the app's audio hardware is started and stopped: the microphone
/// (`MicrophoneSource`) and face to face's loudspeaker (`EngineAudioOutput`),
/// which share one audio session.
///
/// All of it happens on one queue, in order, never on the main thread, because
/// these calls block. Measured on an iPhone 11 Pro Max (2026-12-09): opening
/// the microphone ~160 ms, starting playback ~50 ms, letting the session go
/// ~130 ms, and ~650 ms if an audio engine is still running then. Up to 2.0.1
/// they ran on the main thread and the screen froze that long: at every Stop
/// after the phone had spoken, and at every press that started listening.
nonisolated final class SharedAudio: @unchecked Sendable {
    static let shared = SharedAudio(session: AVAudioSession.sharedInstance())

    /// How long the loudspeaker stays ready after a replay while not
    /// listening (the next tap often follows), before the session is let go.
    static let idleSeconds = 1.0

    private let session: RecordingSession
    private let idleSeconds: Double
    private let queue = DispatchQueue(label: "com.deskfox.catchline.audio", qos: .userInitiated)

    // Only touched on `queue`.
    private var microphoneOn = false
    private var loudspeaker: LoudspeakerEngine?
    /// Bumped whenever the loudspeaker is used, so an older "let it go" is dropped.
    private var loudspeakerUse = 0

    init(session: RecordingSession, idleSeconds: Double = SharedAudio.idleSeconds) {
        self.session = session
        self.idleSeconds = idleSeconds
    }

    /// Runs `work` on the audio queue, after everything asked before it. The
    /// caller waits without blocking its thread.
    func run<T: Sendable>(_ work: @escaping @Sendable () throws -> T) async throws -> T {
        try await withCheckedThrowingContinuation { continuation in
            queue.async { continuation.resume(with: Result(catching: work)) }
        }
    }

    /// Same, without waiting for it.
    func enqueue(_ work: @escaping @Sendable () -> Void) {
        queue.async(execute: work)
    }

    // MARK: - Microphone (on the queue)

    /// Takes the session for capture: face to face (`loudspeaker`) or caption mode.
    func microphoneWillStart(loudspeaker wantsLoudspeaker: Bool) throws {
        dispatchPrecondition(condition: .onQueue(queue))
        if !wantsLoudspeaker { stopLoudspeaker() } // captions only record: nothing can play in that session
        try AudioRoute.configure(session, loudspeaker: wantsLoudspeaker)
        try session.activate()
        microphoneOn = true
        if wantsLoudspeaker { session.forceSpeaker() }
    }

    /// The end of listening is the end of speaking too: the phone goes quiet
    /// at once, and its engine is off before the session is let go (with it
    /// running, that takes ~0.65 s instead of ~0.13 s).
    func microphoneWillStop() {
        dispatchPrecondition(condition: .onQueue(queue))
        stopLoudspeaker()
    }

    /// The microphone's engine is off: let the session go, so other apps'
    /// audio can resume.
    func microphoneDidStop() {
        dispatchPrecondition(condition: .onQueue(queue))
        microphoneOn = false
        letSessionGo()
    }

    // MARK: - Loudspeaker (on the queue)

    /// `engine` is about to play. While listening the session is already set
    /// up; a replay after Stop takes it for itself.
    func loudspeakerWillStart(_ engine: LoudspeakerEngine) throws {
        dispatchPrecondition(condition: .onQueue(queue))
        loudspeakerUse += 1
        loudspeaker = engine
        if !microphoneOn {
            try AudioRoute.configure(session, loudspeaker: true)
            try session.activate()
        }
        session.forceSpeaker()
    }

    /// Nothing left to play. While listening the engine stays ready for the
    /// next sentence; otherwise it and the session are let go shortly after,
    /// or the phone would keep both running (and other apps silent) for good.
    func loudspeakerIsIdle() {
        dispatchPrecondition(condition: .onQueue(queue))
        guard loudspeaker != nil, !microphoneOn else { return }
        loudspeakerUse += 1
        let use = loudspeakerUse
        queue.asyncAfter(deadline: .now() + idleSeconds) { [self] in
            guard loudspeakerUse == use, loudspeaker != nil, !microphoneOn else { return }
            stopLoudspeaker()
            letSessionGo()
        }
    }

    private func letSessionGo() {
        #if DEBUG
        let began = SelfTest.nowMs()
        #endif
        var failure: Error?
        do { try session.deactivate() } catch { failure = error }
        if let failure { print("[audio] the session wasn't let go:", failure) }
        #if DEBUG
        var fields: [String: Any] = ["ms": (SelfTest.nowMs() - began).rounded()]
        if let failure { fields["error"] = "\(failure)" }
        SelfTest.mark("session.released", fields)
        #endif
    }

    private func stopLoudspeaker() {
        loudspeakerUse += 1
        loudspeaker?.shutDown()
        loudspeaker = nil
    }
}

/// The engine that plays through the loudspeaker, as `SharedAudio` sees it.
nonisolated protocol LoudspeakerEngine: AnyObject {
    /// Drops whatever is queued and stops the engine (on the audio queue).
    func shutDown()
}
