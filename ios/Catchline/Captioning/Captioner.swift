import Foundation
import Observation
import UIKit

struct CaptionSettings {
    /// A Soniox code, or `Language.auto`.
    var sourceLang: String
    var targetLang: String
    /// Names, companies, jargon — comma or newline separated.
    var terms: String
    var background: String

    func sonioxConfig() -> SonioxConfig {
        var seen = Set<String>()
        let termList = terms
            .split(whereSeparator: { $0 == "," || $0 == "，" || $0.isNewline })
            .map { $0.trimmingCharacters(in: .whitespaces) }
            .filter { !$0.isEmpty && seen.insert($0).inserted }
        let text = background.trimmingCharacters(in: .whitespacesAndNewlines)
        let context = termList.isEmpty && text.isEmpty
            ? nil
            : SonioxConfig.Context(terms: termList.isEmpty ? nil : termList, text: text.isEmpty ? nil : text)
        return SonioxConfig(
            model: AppConfig.sonioxModel,
            languageHints: sourceLang == Language.auto ? Language.autoHints(target: targetLang) : [sourceLang],
            translation: sourceLang == targetLang ? nil : .init(targetLanguage: targetLang),
            context: context
        )
    }
}

/// Keeps one live captioning stream running until `stop()`.
///
/// The microphone runs continuously; Soniox streams come and go underneath.
/// Audio captured while (re)connecting is buffered and sent first, and the
/// transcript lives here rather than in a stream, so reconnects (network
/// drops, the per-stream duration cap, expired keys) never lose captions.
///
/// Soniox bills the whole stream, silence included, and so do we (the lease
/// runs on the server's clock). So after `idleCloseSeconds` without sound the
/// stream is finished and the lease settled; the mic keeps listening locally,
/// and the first loud chunk reopens a stream, led by ~1 s of pre-roll so the
/// first words aren't lost.
@Observable
final class Captioner {
    enum Status {
        case idle, starting, live, reconnecting, interrupted, stopping, quotaExhausted, error
        /// Silence: no stream open (nothing billed); the next sound reconnects.
        case waiting

        var label: String {
            switch self {
            case .idle: String(localized: "Ready")
            case .starting: String(localized: "Connecting…")
            case .live: String(localized: "Live")
            case .waiting: String(localized: "Waiting for speech")
            case .reconnecting: String(localized: "Reconnecting…")
            case .interrupted: String(localized: "Paused")
            case .stopping: String(localized: "Finishing…")
            case .quotaExhausted: String(localized: "Out of time")
            case .error: String(localized: "Error")
            }
        }

        var isActive: Bool { [.starting, .live, .reconnecting, .interrupted, .waiting].contains(self) }
    }

    private(set) var status: Status = .idle
    private(set) var message: String?
    private(set) var startedAt: Date?
    private(set) var endedAt: Date?
    let transcript = Transcript()

    /// Latest allowance from the server; drives the "remaining" display.
    private(set) var plan: PlanStatus?
    /// When the current lease started, for the local countdown between server updates.
    private(set) var leaseStartedAt: Date?

    /// What the stream returns, in order, for face-to-face mode: tokens (after
    /// the transcript has applied them) and `finalize` markers coming back.
    enum StreamEvent {
        case tokens([SonioxToken])
        /// Soniox's `<fin>` for this `finalize` id: everything sent before it is
        /// final. Also sent when a stream ends with the marker unanswered.
        case marker(Int)
    }

    var onStreamEvent: ((StreamEvent) -> Void)?
    /// Soniox refused a two-way pair; captions fell back to one-way.
    var onTwoWayUnsupported: ((String) -> Void)?
    /// Face-to-face: the phone is speaking, so the microphone is replaced by
    /// silence (F2F-07).
    var micMuted: Bool {
        get { line.muted }
        set { line.muted = newValue }
    }

    private(set) var isFaceToFace = false
    /// From `start` (the microphone may still be opening) to `stop`.
    var isRunning: Bool { wantRunning }
    /// The stream config in effect (the next stream opens with it).
    private(set) var config: SonioxConfig?

    private let api: APIClient
    private var source: AudioSource?
    private var audioContinuation: AsyncStream<PumpItem>.Continuation?
    private var pumpTask: Task<Void, Never>?
    private var runTask: Task<Void, Never>?
    /// The stream currently accepting audio; nil while (re)connecting.
    private var stream: CaptionStream?
    /// The run loop is reading an open stream (maybe one that only finishes
    /// its last words): Stop waits for those. Otherwise there are none.
    private var receiving = false
    private var pending: [Outgoing] = []
    private var wantRunning = false
    /// Face-to-face audio path (caption mode: straight through).
    private var line = HoldbackLine()
    /// Config to use if Soniox refuses the current two-way pair.
    private var twoWayFallback: SonioxConfig?
    /// Bumped on every reconfigure, so a stream opened with an old config is dropped.
    private var configVersion = 0
    private var nextMarker = 1
    /// `finalize` requests sent and not yet answered, per stream, oldest first.
    private var markersInFlight: [(stream: ObjectIdentifier, id: Int)] = []
    /// The talk bar is held: keeps the stream from closing for silence.
    private var holding = false

    /// Microphone events and face-to-face commands, handled strictly in order.
    private enum PumpItem: Sendable {
        case capture(AudioCaptureEvent)
        case open(Int)
        case close(Int)
        /// The stream start opens the window (no `finalize`).
        case openAtStart
        /// End the window without a `finalize` (tap / slide-off).
        case drop
    }
    /// Closed for silence: audio only feeds `preroll` until something loud.
    private var dormant = false
    private var preroll: [Data] = []
    private var lastSoundAt = Date.distantPast
    private var wake: CheckedContinuation<Void, Never>?

    /// ~20 s of 16 kHz Int16 audio kept while disconnected.
    private static let maxPendingBytes = 16_000 * 2 * 20
    /// Audio kept while dormant, sent first when a stream reopens.
    private static let prerollBytes = 16_000 * 2 * 1
    /// Close the stream after this long without sound. Long enough that
    /// pauses, thinking and turn-taking don't cut a conversation up.
    @ObservationIgnored var idleCloseSeconds = 20.0
    /// Stop waits for the last words, but gives up after this long without
    /// anything from Soniox (a dead connection)…
    @ObservationIgnored var stopLimit: Duration = .seconds(5)
    /// …and after this long in any case (a connection slower than speech is
    /// still catching up: the words keep coming).
    @ObservationIgnored var longestStop: Duration = .seconds(20)
    /// When the last message came from Soniox.
    @ObservationIgnored private var lastReplyAt = ContinuousClock.now
    /// Chunk RMS (full scale 1.0) counted as sound, about -44 dBFS: low, so
    /// quiet and far-away voices (a phone on speaker) still count.
    static let soundRMS = 0.006

    /// Tests replace these (no microphone, no system prompt).
    @ObservationIgnored var makeSource: (_ loudspeaker: Bool) -> AudioSource = { Captioner.microphone(loudspeaker: $0) }
    @ObservationIgnored var requestMicrophone: () async -> Bool = { await MicrophonePermission.request() }
    @ObservationIgnored var makeStream: (_ apiKey: String) -> CaptionStream = { SonioxStream(apiKey: $0) }
    @ObservationIgnored var startLease: () async throws -> SessionLease
    @ObservationIgnored var endLease: () async throws -> PlanStatus

    init(api: APIClient) {
        self.api = api
        startLease = { try await api.startSession() }
        endLease = { try await api.endSession() }
    }

    /// Seconds left right now: server figure minus time streamed in this lease.
    func remainingSeconds(at date: Date = .now) -> Int? {
        guard let plan else { return nil }
        let streamed = leaseStartedAt.map { Int(date.timeIntervalSince($0)) } ?? 0
        return max(0, plan.remainingSeconds - streamed)
    }

    func refreshPlan() async {
        guard !wantRunning else { return }
        do { plan = try await api.status() } catch { print("[captioner] status failed:", error) }
    }

    func start(with settings: CaptionSettings) async {
        await start(config: settings.sonioxConfig(), faceToFace: false, twoWayFallback: nil)
    }

    /// Face-to-face starts with its own config (two-way once the other
    /// language is known) and plays through the loudspeaker.
    ///
    /// Face to face can start straight from a hold on the talk bar
    /// (`openTalkWindow`): the window's opening `finalize` goes in before the
    /// very first microphone chunk, so everything said from the touch on is in
    /// the window; it waits in `pending` with the audio until the stream is up.
    /// Returns that marker's id. `keepTranscript`: earlier captions stay
    /// (face to face has no "clear and start" step).
    @discardableResult
    func start(config newConfig: SonioxConfig, faceToFace: Bool, twoWayFallback fallback: SonioxConfig?,
               keepTranscript: Bool = false, openTalkWindow: Bool = false) async -> Int? {
        guard !wantRunning, status != .stopping else { return nil }
        #if DEBUG
        SelfTest.mark("captions.start_requested", ["faceToFace": faceToFace, "holdStart": openTalkWindow])
        #endif
        guard await requestMicrophone() else {
            status = .error
            message = String(localized: "Microphone access is off. Turn it on in Settings → CatchLine.")
            return nil
        }
        guard !wantRunning else { return nil } // a second tap while iOS answered

        if !keepTranscript || startedAt == nil {
            transcript.reset()
            startedAt = .now
        }
        pending = []
        preroll = []
        dormant = false
        lastSoundAt = .now
        config = newConfig
        twoWayFallback = fallback
        configVersion += 1
        markersInFlight = []
        holding = false
        isFaceToFace = faceToFace
        line = Self.line(faceToFace: faceToFace)
        endedAt = nil
        message = nil
        wantRunning = true
        status = .starting // at once: the microphone takes a moment to open

        let (events, continuation) = AsyncStream.makeStream(of: PumpItem.self)
        audioContinuation = continuation
        var window: Int?
        if openTalkWindow, faceToFace {
            // The stream start is the window's opening: no `finalize` over the
            // first (silent) audio. The id is never sent; treat it as reached.
            holding = true
            window = nextMarker
            nextMarker += 1
            continuation.yield(.openAtStart) // ahead of the first chunk
        }
        // Only the pump sends audio, so chunks always go out in order.
        pumpTask = Task { [weak self] in
            for await item in events {
                guard let self else { return }
                switch item {
                case let .capture(event): await self.handle(event)
                case let .open(id):
                    self.wakeForPress()
                    await self.route(self.line.open(id: id))
                case let .close(id): await self.route(self.line.close(id: id))
                case .openAtStart: self.line.openAtStreamStart()
                case .drop: await self.route(self.line.dropWindow())
                }
            }
        }
        runTask = nil

        let source = makeSource(faceToFace)
        self.source = source
        do {
            // Off the main thread: the talk bar (or Start) must react at once.
            try await SharedAudio.shared.run { try source.start { continuation.yield(.capture($0)) } }
        } catch {
            guard self.source === source else { return nil } // stopped meanwhile
            self.source = nil
            wantRunning = false
            holding = false
            audioContinuation = nil
            continuation.finish()
            status = .error
            message = String(localized: "Couldn’t start the microphone: \(error.localizedDescription)")
            return nil
        }
        // Stopped while the microphone was opening: `stop` closes it again.
        guard self.source === source else { return nil }
        UIApplication.shared.isIdleTimerDisabled = true
        runTask = Task { [weak self] in
            await self?.runLoop()
        }
        return window
    }

    func stop() async {
        guard wantRunning else { return }
        #if DEBUG
        SelfTest.mark("captions.stop_requested")
        defer { SelfTest.mark("captions.stopped", ["audio_sent_s": Double(audioBytesSent) / 32_000]) }
        #endif
        wantRunning = false
        status = .stopping
        message = nil // e.g. "captions resume automatically": not any more
        resumeWake()
        let (pump, run) = (pumpTask, runTask)
        let began = ContinuousClock.now

        if let source {
            self.source = nil
            // Off the main thread, like starting it (0.15–0.7 s on a phone).
            try? await SharedAudio.shared.run { source.stop() }
        }
        audioContinuation?.finish()
        audioContinuation = nil
        await waitWhileAnswered(pump, since: began) // flush captured audio into the live stream

        // Ask Soniox to finalize the tail; the run loop exits on `finished`.
        if let stream { Task { await stream.finish() } }
        if receiving { await waitWhileAnswered(run, since: began) }
        // Connecting, or out of time: cancelling closes the socket. From here
        // on neither task touches anything; what they leave is cleared here.
        run?.cancel()
        pump?.cancel()
        let soon = ContinuousClock.now + .seconds(1)
        await Self.wait(for: run, until: soon)
        await Self.wait(for: pump, until: soon)
        stream = nil
        receiving = false
        leaseStartedAt = nil

        transcript.commitLive()
        endedAt = .now
        UIApplication.shared.isIdleTimerDisabled = false
        status = .idle
        // Settle the lease by server clock and refresh what's left.
        if let latest = try? await endLease() { plan = latest }
    }

    /// Until `task` is over, or Soniox has been silent too long (see `stopLimit`).
    private func waitWhileAnswered(_ task: Task<Void, Never>?, since began: ContinuousClock.Instant) async {
        func deadline() -> ContinuousClock.Instant { min(max(began, lastReplyAt) + stopLimit, began + longestStop) }
        while await !Self.wait(for: task, until: deadline()), deadline() > .now {}
    }

    /// Until `task` is over (true) or it's `deadline`: on a bad network some
    /// of what it waits for can't be hurried.
    @discardableResult
    private static func wait(for task: Task<Void, Never>?, until deadline: ContinuousClock.Instant) async -> Bool {
        guard let task else { return true }
        let (over, signal) = AsyncStream.makeStream(of: Bool.self)
        let watch = Task { await task.value; signal.yield(true) }
        let alarm = Task { try? await Task.sleep(until: deadline, clock: .continuous); signal.yield(false) }
        defer {
            watch.cancel()
            alarm.cancel()
        }
        for await ended in over { return ended }
        return true
    }

    #if DEBUG
    /// Unit tests: "running" in face-to-face mode with no microphone, backend
    /// or stream, so the talk-bar logic can be driven with recorded tokens.
    func startForTesting(config newConfig: SonioxConfig) {
        config = newConfig
        isFaceToFace = true
        line = Self.line(faceToFace: true)
        wantRunning = true
        let (items, continuation) = AsyncStream.makeStream(of: PumpItem.self)
        audioContinuation = continuation
        // The real pump (minus the network): audio and markers queue in `pending`.
        pumpTask = Task { [weak self] in
            for await item in items {
                guard let self else { return }
                switch item {
                case let .capture(event): await self.handle(event)
                case let .open(id): await self.route(self.line.open(id: id))
                case let .close(id): await self.route(self.line.close(id: id))
                case .openAtStart: self.line.openAtStreamStart()
                case .drop: await self.route(self.line.dropWindow())
                }
            }
        }
    }

    /// Unit tests: what `Captioner.start(openTalkWindow:)` does for the window.
    func openTalkWindowAtStartForTesting() -> Int? {
        guard wantRunning, isFaceToFace, let audioContinuation else { return nil }
        holding = true
        let id = nextMarker
        nextMarker += 1
        audioContinuation.yield(.openAtStart)
        return id
    }

    /// Unit tests: what waits to be sent (no stream in tests).
    var pendingForTesting: [Outgoing] { pending }

    /// Unit tests: one microphone chunk into the pump.
    func feedForTesting(_ chunk: Data) {
        audioContinuation?.yield(.capture(.chunk(chunk)))
    }

    /// Unit tests: the id of the last `finalize` handed out.
    var lastMarkerForTesting: Int { nextMarker - 1 }

    /// Measurements: when the first microphone chunk of the app run arrived.
    @ObservationIgnored var firstChunkAt: Date?
    /// Measurements: when the first stream of the app run went live.
    @ObservationIgnored var firstLiveAt: Date?

    /// Self-test: audio bytes sent to Soniox this app run (it's billed per minute).
    @ObservationIgnored private var audioBytesSent = 0
    @ObservationIgnored private var lastProbedStream: ObjectIdentifier?

    /// Self-test probe: one line per server message, what it carried.
    nonisolated static func probe(_ tokens: [SonioxToken]) {
        guard SelfTest.isEnabled else { return }
        var finalSource = "", finalTranslation = "", liveSource = "", liveTranslation = ""
        var markers = 0, endpoints = 0, languages = Set<String>()
        for token in tokens {
            if token.text == "<fin>" { markers += 1; continue }
            if token.text == "<end>" { endpoints += 1; continue }
            switch (token.isFinal, token.isTranslation) {
            case (true, false): finalSource += token.text
            case (true, true): finalTranslation += token.text
            case (false, false): liveSource += token.text
            case (false, true): liveTranslation += token.text
            }
            if !token.isTranslation, let language = token.language { languages.insert(language) }
        }
        var fields: [String: Any] = [:]
        if !finalSource.isEmpty { fields["fs"] = finalSource }
        if !finalTranslation.isEmpty { fields["ft"] = finalTranslation }
        if !liveSource.isEmpty { fields["ls"] = liveSource }
        if !liveTranslation.isEmpty { fields["lt"] = liveTranslation }
        if markers > 0 { fields["fin"] = markers }
        if endpoints > 0 { fields["end"] = endpoints }
        if !languages.isEmpty { fields["lang"] = languages.sorted().joined(separator: ",") }
        SelfTest.mark("tokens", fields)
    }
    #endif

    // MARK: - Face to face

    /// Finger down on the talk bar: a `finalize` ~0.3 s back marks the start
    /// of the window. Returns the marker id (answered via `onStreamEvent`).
    func pressToTalk() -> Int? {
        guard wantRunning, isFaceToFace, let audioContinuation else { return nil }
        holding = true
        lastSoundAt = .now
        let id = nextMarker
        nextMarker += 1
        audioContinuation.yield(.open(id))
        return id
    }

    /// Finger up: the closing `finalize` follows the last ~0.2 s of audio.
    func releaseToTalk() -> Int? {
        guard wantRunning, isFaceToFace, let audioContinuation else { return nil }
        holding = false
        lastSoundAt = .now
        let id = nextMarker
        nextMarker += 1
        audioContinuation.yield(.close(id))
        return id
    }

    /// Tap or slide-off of a hold that started the session: end the window
    /// without any `finalize` (nothing to slice, and a finalize over near
    /// silence can make Soniox invent a word).
    func dropTalkWindow() {
        guard wantRunning, isFaceToFace, let audioContinuation else { return }
        holding = false
        lastSoundAt = .now
        audioContinuation.yield(.drop)
    }

    /// The audio of the last closed talk window (pre-roll included).
    func takeTalkWindow() -> [Data] {
        line.takeWindow()
    }

    /// Reopens the stream with a new config (e.g. one-way → two-way once the
    /// other person's language is known). Audio meanwhile waits in `pending`,
    /// so nothing is lost. `replay` goes first on the new stream, between two
    /// markers whose ids are returned: the user's words from a talk window,
    /// sent again so they get translated (F2F-02).
    @discardableResult
    func reconfigure(_ newConfig: SonioxConfig, twoWayFallback fallback: SonioxConfig?, replay: [Data] = []) -> (open: Int, close: Int)? {
        guard wantRunning else { return nil }
        config = newConfig
        twoWayFallback = fallback
        configVersion += 1
        var markers: (open: Int, close: Int)?
        var front: [Outgoing] = []
        if !replay.isEmpty {
            let ids = (open: nextMarker, close: nextMarker + 1)
            nextMarker += 2
            markers = ids
            front = [.finalize(id: ids.open)] + replay.map(Outgoing.audio) + [.finalize(id: ids.close)]
        }
        if dormant {
            if !front.isEmpty {
                dormant = false
                pending = front + preroll.map(Outgoing.audio)
                preroll = []
                lastSoundAt = .now
                resumeWake()
            }
        } else {
            pending = front + pending
            if let stream {
                // Same hand-over as a lease rotation: new audio queues, the old
                // stream finalizes what it has, the run loop opens the next one.
                self.stream = nil
                Task { await stream.finish() }
            }
        }
        return markers
    }

    private static func line(faceToFace: Bool) -> HoldbackLine {
        faceToFace
            ? HoldbackLine(holdbackBytes: HoldbackLine.faceToFaceHoldback, trailingBytes: HoldbackLine.faceToFaceTrailing)
            : HoldbackLine()
    }

    private func wakeForPress() {
        guard dormant else { return }
        print("[captioner] talk bar: reopening")
        dormant = false
        pending = preroll.map(Outgoing.audio)
        preroll = []
        resumeWake()
    }

    /// Face to face: applies tokens to the transcript and hands them to the
    /// observer run by run, turning each `<fin>` into the id of the `finalize`
    /// it answers — in order, so the observer can open and close the held row
    /// exactly at the window's edges.
    private func deliver(_ tokens: [SonioxToken], from stream: CaptionStream) {
        guard let onStreamEvent else { return }
        Self.splitAtMarkers(tokens) { run in
            transcript.apply(run)
            if !run.isEmpty { onStreamEvent(.tokens(run)) }
        } marker: {
            let key = ObjectIdentifier(stream)
            if let i = markersInFlight.firstIndex(where: { $0.stream == key }) {
                #if DEBUG
                SelfTest.mark("finalize.ack", ["id": markersInFlight[i].id])
                #endif
                onStreamEvent(.marker(markersInFlight.remove(at: i).id))
            }
        }
    }

    /// Calls `run` for the tokens between `<fin>`s (always once for the tail,
    /// so non-final text is refreshed) and `marker` for each `<fin>`.
    static func splitAtMarkers(_ tokens: [SonioxToken], run: ([SonioxToken]) -> Void, marker: () -> Void) {
        var current: [SonioxToken] = []
        for token in tokens {
            if token.isFinal && token.isFinalizeMarker {
                if !current.isEmpty { run(current) }
                current = []
                marker()
            } else {
                current.append(token)
            }
        }
        run(current)
    }

    /// A stream is gone: whatever it was going to finalize, it has.
    private func releaseMarkers(of stream: CaptionStream) {
        let key = ObjectIdentifier(stream)
        let done = markersInFlight.filter { $0.stream == key }.map(\.id)
        markersInFlight.removeAll { $0.stream == key }
        for id in done { onStreamEvent?(.marker(id)) }
    }

    // MARK: - Run loop

    /// Once `stop` has cancelled it, it must not touch anything any more: what
    /// it waits for can outlast Stop, and a new session may be running.
    private func runLoop() async {
        func giveUp(_ status: Status, _ message: String) {
            if !Task.isCancelled { fail(status, message) }
        }
        var failures = 0
        while wantRunning && !Task.isCancelled {
            if dormant {
                // Settle the lease now so the silence isn't billed, then wait.
                if let latest = try? await endLease() { plan = latest }
                guard wantRunning, !Task.isCancelled else { break }
                if dormant, status != .interrupted { status = .waiting }
                await waitForSound()
                guard wantRunning, !Task.isCancelled else { break }
            }
            if status != .interrupted { status = failures == 0 ? .starting : .reconnecting }
            var openedAt: Date?
            do {
                guard let config else { return }
                let version = configVersion
                let lease = try await startLease()
                guard wantRunning, !Task.isCancelled else { break }
                plan = lease.plan
                #if DEBUG
                SelfTest.mark("lease.ok", ["seconds": lease.leaseSeconds])
                #endif
                let stream = makeStream(lease.apiKey)
                try await stream.open(config: config)
                #if DEBUG
                await SelfTest.slowConnect()
                #endif
                guard wantRunning, !Task.isCancelled else {
                    // Stopped while connecting: nothing may come back to life.
                    stream.close()
                    break
                }
                #if DEBUG
                SelfTest.mark("ws.open", ["twoWay": config.isTwoWay])
                #endif
                if version != configVersion {
                    // Reconfigured while connecting: open again with the new config.
                    stream.close()
                    continue
                }

                transcript.sessionRestarted()
                self.stream = stream
                receiving = true
                openedAt = .now
                leaseStartedAt = openedAt
                if status != .interrupted { status = .live }
                #if DEBUG
                if firstLiveAt == nil { firstLiveAt = .now }
                #endif
                message = nil

                // Rotate shortly before Soniox's hard cut at the lease limit:
                // detach the stream (new audio queues in `pending`), then ask
                // it to finalize, so the words in flight aren't lost.
                let rotateAfter = max(Double(lease.leaseSeconds) - 3, Double(lease.leaseSeconds) * 0.8)
                let rotation = Task { [weak self] in
                    try? await Task.sleep(for: .seconds(rotateAfter))
                    guard let self, !Task.isCancelled, self.stream === stream else { return }
                    self.stream = nil
                    await stream.finish()
                }
                // Close for silence the same way.
                let idleWatch = Task { [weak self] in
                    while !Task.isCancelled {
                        try? await Task.sleep(for: .seconds(1))
                        guard let self, self.stream === stream else { return }
                        if Date.now.timeIntervalSince(self.lastSoundAt) >= self.idleCloseSeconds {
                            print("[captioner] silence: closing the stream")
                            self.dormant = true
                            self.stream = nil
                            await stream.finish()
                            return
                        }
                    }
                }
                defer {
                    rotation.cancel()
                    idleWatch.cancel()
                    stream.close()
                    if !Task.isCancelled {
                        self.stream = nil
                        receiving = false
                        leaseStartedAt = nil
                    }
                    releaseMarkers(of: stream)
                    #if DEBUG
                    SelfTest.mark("ws.closed")
                    #endif
                }
                while true {
                    let response = try await stream.receive()
                    lastReplyAt = .now
                    if let tokens = response.tokens, !tokens.isEmpty {
                        #if DEBUG
                        Self.probe(tokens)
                        #endif
                        if isFaceToFace, onStreamEvent != nil {
                            deliver(tokens, from: stream)
                        } else {
                            transcript.apply(tokens)
                        }
                    }
                    if response.finished == true { break }
                }
                // Server ended the stream: our stop(), silence, or the lease
                // ran out. Loop around for the next lease (or a quota error).
                failures = 0
            } catch let APIError.quotaExhausted(latest) {
                #if DEBUG
                SelfTest.mark("quota.exhausted")
                #endif
                if let latest { plan = latest }
                giveUp(.quotaExhausted, plan?.kind == .free ? String(localized: "You’ve used today’s free minutes") : String(localized: "You’ve used this period’s hours"))
                return
            } catch APIError.attestationUnsupported {
                giveUp(.error, String(localized: "This device doesn’t support App Attest, which CatchLine requires"))
                return
            } catch let error as SonioxServerError where config?.isTwoWay == true && SonioxConfig.isUnsupportedTwoWay(error) && twoWayFallback != nil {
                // The two languages can't be translated both ways: keep going as
                // one-way captions instead of stopping (face to face).
                guard !Task.isCancelled else { break }
                print("[captioner] two-way refused:", error.message)
                config = twoWayFallback
                twoWayFallback = nil
                configVersion += 1
                failures = 0
                onTwoWayUnsupported?(error.message)
            } catch let error as SonioxServerError where error.code == 400 || error.code == 402 {
                // Bad config or Soniox balance/budget exhausted: retrying won't help.
                giveUp(.error, "Soniox：\(error.message)")
                return
            } catch {
                guard wantRunning, !Task.isCancelled else { break }
                // A long healthy stream resets the backoff.
                if let openedAt, Date.now.timeIntervalSince(openedAt) > 30 { failures = 0 }
                failures += 1
                if status != .interrupted { status = .reconnecting }
                print("[captioner] stream failed (\(failures)):", error)
                let delay = min(15.0, 0.5 * pow(2, Double(failures - 1)))
                try? await Task.sleep(for: .seconds(delay))
            }
        }
    }

    private func handle(_ event: AudioCaptureEvent) async {
        switch event {
        case let .chunk(data):
            #if DEBUG
            if firstChunkAt == nil { firstChunkAt = .now }
            #endif
            // The phone's own voice (muted) never counts as sound.
            if !line.muted, Self.rms(data) >= Self.soundRMS {
                lastSoundAt = .now
                if dormant {
                    print("[captioner] sound: reopening")
                    dormant = false
                    pending = preroll.map(Outgoing.audio)
                    preroll = []
                    resumeWake()
                }
            }
            if holding { lastSoundAt = .now }
            await route(line.push(data))
        case .interrupted:
            guard wantRunning else { return } // stopping
            status = .interrupted
            message = String(localized: "The microphone is in use by the system (e.g. a call). Captions resume automatically afterwards.")
        case .resumed:
            if status == .interrupted {
                status = dormant ? .waiting : stream == nil ? .reconnecting : .live
                message = nil
            }
        case let .failed(reason):
            message = String(localized: "Microphone error: \(reason)")
        }
    }

    /// Sends audio and markers on to the stream, or keeps them while there is
    /// none (dormant: audio only feeds `preroll`; connecting: `pending`).
    private func route(_ items: [Outgoing]) async {
        for item in items {
            // Stopped, and this took too long: `stream` may be the next session's.
            if Task.isCancelled { return }
            if dormant {
                switch item {
                case let .audio(data):
                    preroll.append(data)
                    var total = preroll.reduce(0) { $0 + $1.count }
                    while total > Self.prerollBytes, preroll.count > 1 {
                        total -= preroll.removeFirst().count
                    }
                case let .finalize(id):
                    // No stream to finalize: nothing more will come for this window.
                    onStreamEvent?(.marker(id))
                }
                continue
            }
            guard let stream else {
                pending.append(item)
                trimPending()
                continue
            }
            var unsent: [Outgoing] = []
            do {
                if !pending.isEmpty {
                    unsent = pending
                    pending = []
                    while let queued = unsent.first {
                        try await send(queued, on: stream)
                        unsent.removeFirst()
                    }
                }
                try await send(item, on: stream)
            } catch {
                // Stopped: the next session must not get this one's audio.
                if Task.isCancelled { return }
                // The receive side sees the same failure and reconnects; what
                // didn't get through goes to the next stream.
                pending += unsent
                pending.append(item)
            }
        }
    }

    private func send(_ item: Outgoing, on stream: CaptionStream) async throws {
        switch item {
        case let .audio(data):
            try await stream.send(audio: data)
            #if DEBUG
            if audioBytesSent == 0 || lastProbedStream != ObjectIdentifier(stream) {
                lastProbedStream = ObjectIdentifier(stream)
                SelfTest.mark("audio.first_sent")
            }
            audioBytesSent += data.count
            #endif
        case let .finalize(id):
            #if DEBUG
            SelfTest.mark("finalize.sent", ["id": id])
            #endif
            // Recorded before sending: the `<fin>` may arrive before send returns.
            markersInFlight.append((ObjectIdentifier(stream), id))
            do {
                try await stream.finalize()
            } catch {
                markersInFlight.removeAll { $0.id == id }
                throw error
            }
        }
    }

    /// Drops the oldest audio beyond `maxPendingBytes`; markers stay.
    private func trimPending() {
        var total = pending.reduce(0) { $0 + $1.audioBytes }
        var i = 0
        while total > Self.maxPendingBytes, i < pending.count {
            if case let .audio(data) = pending[i] {
                total -= data.count
                pending.remove(at: i)
            } else {
                i += 1
            }
        }
    }

    private func fail(_ status: Status, _ message: String) {
        guard wantRunning else { return } // stopped meanwhile: `stop` ends the session, nothing to report
        wantRunning = false
        resumeWake()
        if let source {
            self.source = nil
            SharedAudio.shared.enqueue { source.stop() }
        }
        audioContinuation?.finish()
        audioContinuation = nil
        UIApplication.shared.isIdleTimerDisabled = false
        transcript.commitLive()
        endedAt = .now
        self.status = status
        self.message = message
        Task { if let latest = try? await endLease() { plan = latest } }
    }

    private func waitForSound() async {
        await withCheckedContinuation { continuation in
            if dormant && wantRunning { wake = continuation } else { continuation.resume() }
        }
    }

    private func resumeWake() {
        wake?.resume()
        wake = nil
    }

    /// Root mean square of 16-bit PCM, full scale 1.0.
    nonisolated static func rms(_ data: Data) -> Double {
        data.withUnsafeBytes { raw in
            let samples = raw.bindMemory(to: Int16.self)
            guard !samples.isEmpty else { return 0 }
            var sum = 0.0
            for sample in samples {
                let x = Double(sample) / 32768
                sum += x * x
            }
            return (sum / Double(samples.count)).squareRoot()
        }
    }

    private static func microphone(loudspeaker: Bool) -> AudioSource {
        #if DEBUG
        let source: AudioSource = ScenarioFeed.shared.map { ScenarioAudioSource(feed: $0, loudspeaker: loudspeaker) }
            ?? AppConfig.audioFilePath.map { FileSource(path: $0, loudspeaker: loudspeaker) }
            ?? MicrophoneSource(loudspeaker: loudspeaker)
        return SessionRecorder.wrap(MicProbe.wrap(source)) // MicProbe: real-iPhone self-test only
        #else
        return MicrophoneSource(loudspeaker: loudspeaker)
        #endif
    }
}
