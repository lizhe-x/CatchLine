@preconcurrency import AVFoundation
import Foundation

/// Where speech audio goes. The real one is an `AVAudioPlayerNode`; tests
/// use a fake to check the playback rules without a device.
@MainActor
protocol AudioOutput: AnyObject {
    func start() throws
    /// Queues PCM (`SpeechAudioFormat`); `played` fires when it has been heard.
    func schedule(_ pcm: Data, played: @escaping @MainActor () -> Void)
    /// Silences everything queued, at once.
    func stop()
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
    }

    /// Stops whatever is playing and plays `audio` as it arrives.
    func play(key: String, audio: AsyncThrowingStream<Data, Error>) {
        stop()
        generation += 1
        let current = generation
        setPlaying(key)
        outstanding = 0
        inputDone = false
        do { try output.start() } catch {
            print("[player] output failed:", error)
            setPlaying(nil)
            return
        }
        feed = Task { [weak self] in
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
        if was != isPlaying { onPlayingChanged?(isPlaying) }
    }
}

/// `AVAudioEngine` + `AVAudioPlayerNode` on the shared session, which face
/// to face sets to the loudspeaker (see `AudioRoute`).
@MainActor
final class EngineAudioOutput: AudioOutput {
    private let engine = AVAudioEngine()
    private let node = AVAudioPlayerNode()
    private let format = AVAudioFormat(standardFormatWithSampleRate: SpeechAudioFormat.sampleRate, channels: 1)!

    init() {
        engine.attach(node)
        engine.connect(node, to: engine.mainMixerNode, format: format)
    }

    func start() throws {
        AudioRoute.forceSpeaker(AVAudioSession.sharedInstance())
        if !engine.isRunning {
            engine.prepare()
            try engine.start()
        }
        if !node.isPlaying { node.play() }
    }

    func schedule(_ pcm: Data, played: @escaping @MainActor () -> Void) {
        let frames = pcm.count / 2
        guard frames > 0, let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(frames)) else {
            played()
            return
        }
        buffer.frameLength = AVAudioFrameCount(frames)
        let out = buffer.floatChannelData![0]
        pcm.withUnsafeBytes { raw in
            let samples = raw.bindMemory(to: Int16.self)
            for i in 0..<frames { out[i] = Float(Int16(littleEndian: samples[i])) / 32768 }
        }
        node.scheduleBuffer(buffer, completionCallbackType: .dataPlayedBack) { _ in
            Task { @MainActor in played() }
        }
    }

    func stop() {
        node.stop() // drops everything queued; completions fire and are ignored
    }
}
