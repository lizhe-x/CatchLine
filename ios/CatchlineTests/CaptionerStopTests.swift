import Foundation
import Network
import Testing
@testable import Catchline

// 2.0.2 (found in review, 2.0.1 has them too): Stop while "Connecting…" left
// the app on "Live" with the microphone off and a dead Stop button; on a dead
// connection Stop took 20–36 s, because nothing it waited for honoured its 5 s.

/// A stream driven by the test. Like the real network, waiting for it doesn't
/// end because a task was cancelled, only when the stream is closed.
nonisolated private final class FakeStream: CaptionStream, @unchecked Sendable {
    private let lock = NSLock()
    private var waiting: CheckedContinuation<SonioxResponse, Error>?
    private var replies: [SonioxResponse] = []
    private var _closed = false
    private var _sent = 0
    let openSeconds: Double
    /// `open` succeeds even after `close` (the worst case: it was just done).
    let opensAnyway: Bool
    /// What the server does with `finish`; nil: nothing, the connection is dead.
    var onFinish: (@Sendable (FakeStream) -> Void)?

    init(openSeconds: Double = 0, opensAnyway: Bool = false) {
        self.openSeconds = openSeconds
        self.opensAnyway = opensAnyway
    }

    var closed: Bool { lock.withLock { _closed } }
    var sent: Int { lock.withLock { _sent } }

    static func sleep(_ seconds: Double) async {
        await withCheckedContinuation { c in DispatchQueue.global().asyncAfter(deadline: .now() + seconds) { c.resume() } }
    }

    func open(config: SonioxConfig) async throws {
        await Self.sleep(openSeconds)
        if closed, !opensAnyway { throw URLError(.cancelled) }
    }

    func send(audio: Data) async throws {
        if closed { throw URLError(.cancelled) }
        lock.withLock { _sent += audio.count }
    }

    func finalize() async throws {}
    func finish() async { onFinish?(self) }

    func reply(_ response: SonioxResponse) {
        let waiter = lock.withLock { () -> CheckedContinuation<SonioxResponse, Error>? in
            guard let waiting else { replies.append(response); return nil }
            self.waiting = nil
            return waiting
        }
        waiter?.resume(returning: response)
    }

    func receive() async throws -> SonioxResponse {
        try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { c in
                let now = lock.withLock { () -> Result<SonioxResponse, Error>? in
                    if _closed { return .failure(URLError(.cancelled)) }
                    if !replies.isEmpty { return .success(replies.removeFirst()) }
                    waiting = c
                    return nil
                }
                if let now { c.resume(with: now) }
            }
        } onCancel: {
            close() // as SonioxStream does
        }
    }

    func close() {
        let waiter = lock.withLock { () -> CheckedContinuation<SonioxResponse, Error>? in
            _closed = true
            defer { waiting = nil }
            return waiting
        }
        waiter?.resume(throwing: URLError(.cancelled))
    }
}

/// A microphone that opens at once and hears nothing.
nonisolated private final class QuietMicrophone: AudioSource, @unchecked Sendable {
    func start(onEvent: @escaping @Sendable (AudioCaptureEvent) -> Void) throws {}
    func stop() {}
}

private func final(_ text: String) -> SonioxToken {
    SonioxToken(text: text, isFinal: true, translationStatus: "original", language: "es")
}

@MainActor
struct CaptionerStopTests {
    private let config = CaptionSettings(sourceLang: "es", targetLang: "zh", terms: "", background: "").sonioxConfig()
    private static let plan = PlanStatus(kind: .free, quotaSeconds: 180, usedSeconds: 0, remainingSeconds: 180, resetsAt: nil, endsAt: nil, productId: nil)

    /// `streams`: handed out in order, one per connection.
    private func make(_ streams: [FakeStream]) -> Captioner {
        let captioner = Captioner(api: APIClient())
        var left = streams
        captioner.makeSource = { _ in QuietMicrophone() }
        captioner.requestMicrophone = { true }
        captioner.makeStream = { _ in left.isEmpty ? FakeStream(openSeconds: 60) : left.removeFirst() }
        captioner.startLease = { SessionLease(apiKey: "key", leaseSeconds: 600, plan: Self.plan) }
        captioner.endLease = { Self.plan }
        return captioner
    }

    private func start(_ captioner: Captioner) async {
        await captioner.start(config: config, faceToFace: false, twoWayFallback: nil)
    }

    private func waitUntil(_ condition: () -> Bool) async {
        for _ in 0..<300 where !condition() { try? await Task.sleep(for: .milliseconds(10)) }
    }

    /// How long Stop took, in seconds.
    private func stop(_ captioner: Captioner) async -> Double {
        let began = Date.now
        await captioner.stop()
        return Date.now.timeIntervalSince(began)
    }

    @Test func stoppingWhileConnectingStops() async {
        let stream = FakeStream(openSeconds: 0.4, opensAnyway: true)
        let captioner = make([stream])
        await start(captioner)
        try? await Task.sleep(for: .milliseconds(100))
        #expect(captioner.status == .starting)
        let seconds = await stop(captioner)
        #expect(seconds < 1.5)
        #expect(captioner.status == .idle)
        #expect(!captioner.isRunning)
        try? await Task.sleep(for: .milliseconds(600)) // the socket is open by now
        #expect(captioner.status == .idle) // and nothing came back to life
        #expect(stream.closed)
    }

    @Test func aDeadConnectionDoesntHoldStopUp() async {
        let stream = FakeStream() // never answers `finish`
        let captioner = make([stream])
        captioner.stopLimit = .milliseconds(400)
        await start(captioner)
        await waitUntil { captioner.status == .live }
        let seconds = await stop(captioner)
        #expect(seconds >= 0.35) // the last words get their chance
        #expect(seconds < 1.4)
        #expect(captioner.status == .idle)
        #expect(captioner.leaseStartedAt == nil) // the countdown ended too
        #expect(stream.closed)
    }

    /// The limit doesn't cost the last words when the server is there.
    @Test func stopWaitsForTheLastWords() async {
        let stream = FakeStream()
        stream.onFinish = { stream in
            DispatchQueue.global().asyncAfter(deadline: .now() + 0.2) {
                stream.reply(SonioxResponse(tokens: [final("Buenos días")], finished: nil, errorCode: nil, errorMessage: nil))
                stream.reply(SonioxResponse(tokens: nil, finished: true, errorCode: nil, errorMessage: nil))
            }
        }
        let captioner = make([stream])
        await start(captioner)
        await waitUntil { captioner.status == .live }
        let seconds = await stop(captioner)
        #expect(seconds < 1)
        #expect(captioner.transcript.rows.map(\.source) == ["Buenos días"])
        #expect(captioner.status == .idle)
    }

    /// Stop gives up on a connection that can't be hurried; when that one is
    /// finally there, a new session is running and stays untouched.
    @Test func aLateConnectionDoesntDisturbTheNextSession() async {
        let late = FakeStream(openSeconds: 1.8, opensAnyway: true), next = FakeStream()
        let captioner = make([late, next])
        await start(captioner)
        try? await Task.sleep(for: .milliseconds(50))
        _ = await stop(captioner)
        #expect(captioner.status == .idle)
        await start(captioner)
        await waitUntil { captioner.status == .live }
        let lease = captioner.leaseStartedAt
        await waitUntil { late.closed }
        try? await Task.sleep(for: .seconds(1)) // the late one has opened meanwhile
        #expect(captioner.status == .live)
        #expect(captioner.isRunning)
        #expect(captioner.leaseStartedAt == lease)
        #expect(!next.closed)
        captioner.stopLimit = .milliseconds(100)
        _ = await stop(captioner)
        #expect(captioner.status == .idle)
    }

    /// Closed for silence, and Stop comes while the lease is being settled.
    @Test func stoppingRightAfterTheSilenceCloseStops() async {
        let stream = FakeStream()
        stream.onFinish = { $0.reply(SonioxResponse(tokens: nil, finished: true, errorCode: nil, errorMessage: nil)) }
        let captioner = make([stream])
        captioner.idleCloseSeconds = 0
        var settling = false
        captioner.endLease = {
            settling = true
            await FakeStream.sleep(0.5)
            return Self.plan
        }
        await start(captioner)
        await waitUntil { settling }
        #expect(captioner.isRunning)
        _ = await stop(captioner)
        #expect(captioner.status == .idle)
        try? await Task.sleep(for: .milliseconds(600))
        #expect(captioner.status == .idle) // not "Waiting for speech"
    }

    /// Out of time, just as the user stops: that's a Stop, not a paywall.
    @Test func anErrorAfterStopIsNobodysBusiness() async {
        let captioner = make([])
        captioner.startLease = {
            await FakeStream.sleep(0.3)
            throw APIError.quotaExhausted(nil)
        }
        await start(captioner)
        try? await Task.sleep(for: .milliseconds(50))
        _ = await stop(captioner)
        try? await Task.sleep(for: .milliseconds(400))
        #expect(captioner.status == .idle)
        #expect(captioner.message == nil)
    }
}

struct SonioxStreamCancelTests {
    /// A server that takes the connection and never says a word: cancelling
    /// the task must end `open` at once (URLSession alone waits on).
    @Test func cancellingClosesASocketThatNeverOpens() async throws {
        let listener = try NWListener(using: .tcp, on: .any)
        listener.newConnectionHandler = { $0.start(queue: .global()) }
        listener.start(queue: .global())
        defer { listener.cancel() }
        for _ in 0..<100 where listener.port == nil || listener.port?.rawValue == 0 { try await Task.sleep(for: .milliseconds(10)) }
        let port = try #require(listener.port?.rawValue)
        let stream = SonioxStream(apiKey: "key", url: try #require(URL(string: "ws://127.0.0.1:\(port)/")))
        let config = CaptionSettings(sourceLang: "es", targetLang: "zh", terms: "", background: "").sonioxConfig()
        let opening = Task { try await stream.open(config: config) }
        try await Task.sleep(for: .milliseconds(300))
        let began = Date.now
        opening.cancel()
        let result = await opening.result
        #expect(throws: (any Error).self) { try result.get() }
        #expect(Date.now.timeIntervalSince(began) < 2)
    }
}
