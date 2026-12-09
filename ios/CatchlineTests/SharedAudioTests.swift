import AVFoundation
import Foundation
import Testing
@testable import Catchline

// 2.0.2: starting and stopping audio never blocks the main thread. On a real
// iPhone 2.0.1 froze for ~0.7 s at Stop (after the phone had spoken) and for
// ~0.36 s at a press that started listening.

/// A loudspeaker engine that writes into the fake session's log.
nonisolated private final class FakeLoudspeaker: LoudspeakerEngine, @unchecked Sendable {
    let session: FakeSession
    init(_ session: FakeSession) { self.session = session }
    func shutDown() { session.log.append("loudspeaker off") }
}

@MainActor
struct SharedAudioTests {
    private let session = FakeSession()

    private func make(idleSeconds: Double = 0.05) -> (SharedAudio, FakeLoudspeaker) {
        (SharedAudio(session: session, idleSeconds: idleSeconds), FakeLoudspeaker(session))
    }

    /// The session's log so far (read on the audio queue, after everything before it).
    private func log(_ audio: SharedAudio) async -> [String] {
        let session = session
        return (try? await audio.run { session.log }) ?? []
    }

    @Test func workRunsInOrderOffTheMainThread() async throws {
        let (audio, _) = make()
        let session = session
        audio.enqueue { Thread.sleep(forTimeInterval: 0.05); session.log.append("first") }
        audio.enqueue { session.log.append("second") }
        let onMain = try await audio.run { session.log.append("third"); return Thread.isMainThread }
        #expect(!onMain)
        #expect(session.log == ["first", "second", "third"])
    }

    /// The 0.7 s freeze: the session was let go with the loudspeaker's engine
    /// still running. It must be off first.
    @Test func stopTurnsTheLoudspeakerOffBeforeTheSessionIsLetGo() async throws {
        let (audio, loudspeaker) = make()
        try await audio.run {
            try audio.microphoneWillStart(loudspeaker: true)
            try audio.loudspeakerWillStart(loudspeaker)
            audio.loudspeakerIsIdle()
        }
        try await Task.sleep(for: .milliseconds(150))
        // While listening it stays ready for the next sentence.
        #expect(await log(audio) == ["playAndRecord", "activate", "speaker", "speaker"])
        try await audio.run {
            audio.microphoneWillStop()
            audio.microphoneDidStop()
        }
        #expect(await log(audio).suffix(2) == ["loudspeaker off", "deactivate"])
    }

    /// Replaying a sentence after Stop: the session is taken for it, and let
    /// go again (other apps' audio resumes) once nothing plays.
    @Test func aReplayAfterStopGivesTheSessionBack() async throws {
        let (audio, loudspeaker) = make()
        try await audio.run { try audio.loudspeakerWillStart(loudspeaker) }
        #expect(await log(audio) == ["playAndRecord", "activate", "speaker"])
        audio.enqueue { audio.loudspeakerIsIdle() }
        try await Task.sleep(for: .milliseconds(200))
        #expect(await log(audio).suffix(2) == ["loudspeaker off", "deactivate"])
    }

    @Test func anotherReplayRightAfterKeepsTheLoudspeaker() async throws {
        let (audio, loudspeaker) = make(idleSeconds: 0.2)
        try await audio.run {
            try audio.loudspeakerWillStart(loudspeaker)
            audio.loudspeakerIsIdle()
        }
        try await audio.run { try audio.loudspeakerWillStart(loudspeaker) } // the next one
        try await Task.sleep(for: .milliseconds(400))
        #expect(await !log(audio).contains("loudspeaker off")) // still playing
        audio.enqueue { audio.loudspeakerIsIdle() }
        try await Task.sleep(for: .milliseconds(400))
        #expect(await log(audio).filter { $0 == "deactivate" }.count == 1)
    }

    /// Listening again before the replay's session was let go: it's the
    /// microphone's now.
    @Test func startingToListenKeepsTheSession() async throws {
        let (audio, loudspeaker) = make()
        try await audio.run {
            try audio.loudspeakerWillStart(loudspeaker)
            audio.loudspeakerIsIdle()
            try audio.microphoneWillStart(loudspeaker: true)
        }
        try await Task.sleep(for: .milliseconds(200))
        #expect(await !log(audio).contains("deactivate"))
    }

    /// Caption mode's session only records: the loudspeaker is off before that.
    @Test func captionsTurnTheLoudspeakerOffFirst() async throws {
        let (audio, loudspeaker) = make(idleSeconds: 5)
        try await audio.run {
            try audio.loudspeakerWillStart(loudspeaker)
            audio.loudspeakerIsIdle()
            try audio.microphoneWillStart(loudspeaker: false)
        }
        #expect(await log(audio).suffix(3) == ["loudspeaker off", "record", "activate"])
    }
}

/// A microphone that takes its time, as a real one does.
nonisolated private final class SlowMicrophone: AudioSource, @unchecked Sendable {
    private let lock = NSLock()
    private var _log: [String] = []
    var log: [String] { lock.withLock { _log } }
    let startSeconds: Double
    let stopSeconds: Double
    let fails: Bool

    init(start: Double = 0, stop: Double = 0, fails: Bool = false) {
        startSeconds = start
        stopSeconds = stop
        self.fails = fails
    }

    private func note(_ what: String) {
        let place = Thread.isMainThread ? "main" : "queue"
        lock.withLock { _log.append("\(what) (\(place))") }
    }

    func start(onEvent: @escaping @Sendable (AudioCaptureEvent) -> Void) throws {
        note("start")
        Thread.sleep(forTimeInterval: startSeconds)
        if fails { throw SpeechError(message: "busy") }
    }

    func stop() {
        note("stop")
        Thread.sleep(forTimeInterval: stopSeconds)
    }
}

@MainActor
struct CaptionerMicrophoneTests {
    private let config = CaptionSettings(sourceLang: "es", targetLang: "zh", terms: "", background: "").faceToFaceConfig(theirs: "es")

    /// `leaseWaits`: the request for a stream stays on its way until Stop
    /// (otherwise it fails at once: the simulator has no App Attest).
    private func make(_ microphone: SlowMicrophone, leaseWaits: Bool = false) -> Captioner {
        let api = APIClient()
        var requests = 0
        api.entitlementProvider = {
            requests += 1
            if leaseWaits, requests == 1 { try? await Task.sleep(for: .seconds(20)) }
            return nil
        }
        let captioner = Captioner(api: api)
        captioner.makeSource = { _ in microphone }
        captioner.requestMicrophone = { true }
        return captioner
    }

    @Test func theScreenStaysAliveWhileTheMicrophoneOpens() async throws {
        let microphone = SlowMicrophone(start: 0.5)
        let captioner = make(microphone, leaseWaits: true)
        let began = Date.now
        let start = Task { await captioner.start(config: config, faceToFace: true, twoWayFallback: nil, openTalkWindow: true) }
        try await Task.sleep(for: .milliseconds(100))
        #expect(Date.now.timeIntervalSince(began) < 0.4) // the main thread wasn't held up
        #expect(captioner.isRunning)
        #expect(captioner.status == .starting) // shown at once
        #expect(await start.value != nil) // the talk window's id
        #expect(microphone.log.first == "start (queue)")
        await captioner.stop()
        #expect(!captioner.isRunning)
        #expect(microphone.log == ["start (queue)", "stop (queue)"])
    }

    /// Stop right after the press, with the microphone still opening.
    @Test func stoppingWhileTheMicrophoneOpensClosesIt() async throws {
        let microphone = SlowMicrophone(start: 0.3)
        let captioner = make(microphone)
        let start = Task { await captioner.start(config: config, faceToFace: true, twoWayFallback: nil, openTalkWindow: true) }
        try await Task.sleep(for: .milliseconds(50))
        await captioner.stop()
        #expect(await start.value == nil) // nothing to talk into
        #expect(microphone.log == ["start (queue)", "stop (queue)"])
        #expect(captioner.status == .idle)
        #expect(!captioner.isRunning)
        try await Task.sleep(for: .milliseconds(100))
        #expect(captioner.status == .idle) // nothing came back to life
    }

    @Test func theScreenStaysAliveWhileStopping() async throws {
        let microphone = SlowMicrophone(stop: 0.5)
        let captioner = make(microphone, leaseWaits: true)
        _ = await captioner.start(config: config, faceToFace: true, twoWayFallback: nil)
        let began = Date.now
        let stop = Task { await captioner.stop() }
        try await Task.sleep(for: .milliseconds(100))
        #expect(Date.now.timeIntervalSince(began) < 0.4)
        #expect(captioner.status == .stopping) // the button reacts at once
        // Nothing new starts on top of a session that is still closing.
        #expect(await captioner.start(config: config, faceToFace: true, twoWayFallback: nil, openTalkWindow: true) == nil)
        await stop.value
        // The stream request that failed meanwhile doesn't turn Stop into an error.
        #expect(captioner.status == .idle)
        #expect(captioner.message == nil)
        #expect(microphone.log == ["start (queue)", "stop (queue)"])
    }

    /// The session ends by itself (out of time, no App Attest…): the
    /// microphone is closed too.
    @Test func aSessionThatFailsClosesTheMicrophone() async throws {
        let microphone = SlowMicrophone()
        let captioner = make(microphone)
        _ = await captioner.start(config: config, faceToFace: true, twoWayFallback: nil)
        for _ in 0..<200 where captioner.isRunning || microphone.log.count < 2 { try await Task.sleep(for: .milliseconds(10)) }
        #expect(captioner.status == .error)
        #expect(microphone.log == ["start (queue)", "stop (queue)"])
    }

    @Test func aMicrophoneThatWontOpenSaysSoAndFreesTheBar() async {
        let microphone = SlowMicrophone(fails: true)
        let captioner = make(microphone)
        let window = await captioner.start(config: config, faceToFace: true, twoWayFallback: nil, openTalkWindow: true)
        #expect(window == nil)
        #expect(captioner.status == .error)
        #expect(captioner.message?.contains("busy") == true)
        #expect(!captioner.isRunning)
    }
}

@MainActor
struct LoudspeakerEngineTests {
    /// Making the playback engine stops other apps' audio on an iPhone, so it
    /// has to wait until the app uses audio itself: not at launch, not when
    /// face to face is merely on screen.
    @Test func thePlaybackEngineIsMadeOnlyOnceItsNeeded() async {
        let output = EngineAudioOutput(audio: SharedAudio(session: FakeSession()))
        #expect(await !output.isMade)
        output.stop()
        output.idle()
        #expect(await !output.isMade)
        output.prepare()
        #expect(await output.isMade)
    }

    @Test func listeningPreparesItAndShowingFaceToFaceDoesnt() async {
        let rig = ColdStartRig()
        await rig.f2f.switchMode(to: .faceToFace)
        rig.f2f.warmUpVoice()
        #expect(rig.output.prepares == 0)
        rig.f2f.press()
        for _ in 0..<100 where !rig.captioner.isRunning { try? await Task.sleep(for: .milliseconds(10)) }
        try? await Task.sleep(for: .milliseconds(30))
        #expect(rig.output.prepares == 1)
    }
}
