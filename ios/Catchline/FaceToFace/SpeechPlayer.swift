@preconcurrency import AVFoundation
import Foundation

/// Where speech audio goes. The real one is an `AVAudioPlayerNode`; tests
/// use a fake to check the playback rules without a device.
@MainActor
protocol AudioOutput: AnyObject {
    /// Gets ready to play; the audio hardware starts off the main thread.
    func start() async throws
    /// Queues PCM (`SpeechAudioFormat`); `played` fires when it has been heard.
    func schedule(_ pcm: Data, played: @escaping @MainActor () -> Void)
    /// Silences everything queued, at once.
    func stop()
    /// Nothing plays any more (the sentence ended or was stopped).
    func idle()
    /// iOS took the audio away (a call, Siri): what was queued won't be heard.
    var onInterrupted: (@MainActor () -> Void)? { get set }
}

extension AudioOutput {
    func idle() {}
    var onInterrupted: (@MainActor () -> Void)? { get { nil } set {} }
}

/// Plays one sentence at a time (F2F-05): starting another stops the current
/// one immediately. Chunks from a stopped sentence that arrive late are
/// ignored. `isPlaying` drives the microphone mute (F2F-07).
@MainActor
@Observable
final class SpeechPlayer {
    /// What's playing, by caller-chosen key (e.g. a sentence id).
    private(set) var playingKey: String?
    var isPlaying: Bool { playingKey != nil }
    /// First chunk of the current sentence handed to the output.
    var onFirstSound: ((String) -> Void)?
    var onPlayingChanged: ((Bool) -> Void)?

    @ObservationIgnored private let output: AudioOutput
    @ObservationIgnored private var generation = 0
    @ObservationIgnored private var feed: Task<Void, Never>?
    @ObservationIgnored private var outstanding = 0
    @ObservationIgnored private var inputDone = false

    init(output: AudioOutput) {
        self.output = output
        // Otherwise "playing" could last forever, with the microphone muted.
        output.onInterrupted = { [weak self] in self?.stop() }
    }

    /// Stops whatever is playing and plays `audio` as it arrives.
    func play(key: String, audio: AsyncThrowingStream<Data, Error>) {
        stop()
        generation += 1
        let current = generation
        setPlaying(key)
        outstanding = 0
        inputDone = false
        feed = Task { [weak self, output] in
            // Stopped before it began: nothing would let go of the output again.
            guard !Task.isCancelled else { return }
            do { try await output.start() } catch {
                print("[player] output failed:", error)
                guard let self, self.generation == current else { return }
                self.setPlaying(nil)
                return
            }
            var first = true
            do {
                for try await chunk in audio {
                    guard let self, self.generation == current else { return }
                    if first {
                        first = false
                        self.onFirstSound?(key)
                    }
                    self.outstanding += 1
                    self.output.schedule(chunk) { [weak self] in self?.chunkPlayed(current) }
                }
            } catch {
                print("[player] speech failed:", error)
            }
            guard let self, self.generation == current else { return }
            self.inputDone = true
            if self.outstanding == 0 { self.setPlaying(nil) }
        }
    }

    func stop() {
        generation += 1
        feed?.cancel()
        feed = nil
        if playingKey != nil {
            #if DEBUG
            let began = SelfTest.nowMs()
            output.stop()
            // How long the main thread waited on the audio engine to stop.
            SelfTest.mark("player.stop", ["ms": (SelfTest.nowMs() - began).rounded()], at: began)
            #else
            output.stop()
            #endif
            setPlaying(nil)
        }
    }

    private func chunkPlayed(_ playedGeneration: Int) {
        guard playedGeneration == generation else { return }
        outstanding -= 1
        if outstanding == 0 && inputDone { setPlaying(nil) }
    }

    private func setPlaying(_ key: String?) {
        let was = isPlaying
        playingKey = key
        guard was != isPlaying else { return }
        if key == nil { output.idle() }
        onPlayingChanged?(isPlaying)
    }
}

/// `AVAudioEngine` + `AVAudioPlayerNode` on the shared session, which face
/// to face sets to the loudspeaker (see `AudioRoute`).
///
/// The engine lives on the audio queue (`SharedAudio`): starting it takes
/// ~50 ms on a phone (more when the session has to be taken first), which
/// froze the screen at the moment the sentence was ready.
nonisolated final class EngineAudioOutput: AudioOutput, LoudspeakerEngine, @unchecked Sendable {
    private let audio: SharedAudio
    // Only touched on the audio queue.
    private let engine = AVAudioEngine()
    private let node = AVAudioPlayerNode()
    private let format = AVAudioFormat(standardFormatWithSampleRate: SpeechAudioFormat.sampleRate, channels: 1)!
    @MainActor var onInterrupted: (@MainActor () -> Void)?

    init(audio: SharedAudio = .shared) {
        self.audio = audio
        _ = NotificationCenter.default.addObserver(
            forName: AVAudioSession.interruptionNotification, object: AVAudioSession.sharedInstance(), queue: nil
        ) { [weak self] note in
            guard let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
                  AVAudioSession.InterruptionType(rawValue: raw) == .began else { return }
            Task { @MainActor in self?.onInterrupted?() }
        }
        audio.enqueue { [self] in
            engine.attach(node)
            engine.connect(node, to: engine.mainMixerNode, format: format)
            #if DEBUG
            // The simulator plays through the Mac: a self-test run stays silent.
            if SelfTest.isEnabled, !DeviceSelfTest.isEnabled { engine.mainMixerNode.outputVolume = 0 }
            #endif
        }
    }

    func start() async throws {
        try await audio.run { [self] in
            try audio.loudspeakerWillStart(self)
            if !engine.isRunning {
                engine.prepare()
                try engine.start()
                node.play()
            } else if !node.isPlaying {
                node.play()
            }
        }
    }

    func schedule(_ pcm: Data, played: @escaping @MainActor () -> Void) {
        audio.enqueue { [self] in
            guard let buffer = buffer(of: pcm) else {
                Task { @MainActor in played() }
                return
            }
            node.scheduleBuffer(buffer, completionCallbackType: .dataPlayedBack) { _ in
                Task { @MainActor in played() }
            }
        }
    }

    func stop() {
        audio.enqueue { [node] in
            node.stop() // drops everything queued; completions fire and are ignored
        }
    }

    func idle() {
        audio.enqueue { [audio] in audio.loudspeakerIsIdle() }
    }

    func shutDown() {
        node.stop()
        engine.stop()
    }

    private func buffer(of pcm: Data) -> AVAudioPCMBuffer? {
        let frames = pcm.count / 2
        guard frames > 0, let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(frames)) else { return nil }
        buffer.frameLength = AVAudioFrameCount(frames)
        let out = buffer.floatChannelData![0]
        pcm.withUnsafeBytes { raw in
            let samples = raw.bindMemory(to: Int16.self)
            for i in 0..<frames { out[i] = Float(Int16(littleEndian: samples[i])) / 32768 }
        }
        return buffer
    }
}
