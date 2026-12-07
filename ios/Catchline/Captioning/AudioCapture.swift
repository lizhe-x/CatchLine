@preconcurrency import AVFoundation
import Foundation

/// Audio we send to Soniox: raw 16 kHz mono little-endian Int16 PCM.
/// (Smallest format Soniox accepts at full quality; no container to restart.)
nonisolated enum StreamAudioFormat {
    static let sampleRate = 16_000.0
    static let sonioxName = "pcm_s16le"
    static let pcm = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: sampleRate, channels: 1, interleaved: true)!
}

nonisolated enum AudioCaptureEvent: Sendable {
    case chunk(Data)
    /// iOS took the mic away (phone call, Siri, another app).
    case interrupted
    /// Capture resumed after an interruption.
    case resumed
    case failed(String)
}

nonisolated protocol AudioSource: AnyObject, Sendable {
    /// Starts capture; events arrive on an arbitrary thread, in order.
    func start(onEvent: @escaping @Sendable (AudioCaptureEvent) -> Void) throws
    func stop()
}

/// Face-to-face audio route (F2F-07): the translation is for the person in
/// front of the user, so it always plays from the phone's loudspeaker, even
/// with headphones or AirPods connected.
///
/// `.playAndRecord` without any Bluetooth option never routes to AirPods
/// (input stays on the phone's microphone, which is the one facing the other
/// person); `.defaultToSpeaker` picks the loudspeaker over the earpiece, and
/// the port override also beats wired headphones. Default mode, no echo
/// cancellation (v1 mutes the microphone while speaking instead).
nonisolated enum AudioRoute {
    /// Sets the session up for capture: face to face (`loudspeaker`) or caption mode.
    ///
    /// Face to face also opts in to haptics while recording: iOS silences
    /// haptics and system sounds while a session uses audio input unless
    /// `allowHapticsAndSystemSoundsDuringRecording` is YES ("Default value is
    /// NO", AVAudioSession.h, iOS 13+), and the talk bar's press/release taps
    /// all happen while the microphone runs. Caption mode keeps the default.
    static func configure(_ session: RecordingSession, loudspeaker: Bool) throws {
        if loudspeaker {
            try session.setCategory(.playAndRecord, mode: .default, options: [.defaultToSpeaker])
            try session.setAllowHapticsAndSystemSoundsDuringRecording(true)
        } else {
            // .record: we only listen. Default mode keeps automatic gain control,
            // which helps with a phone on speaker across the table.
            try session.setCategory(.record, mode: .default, options: [])
            // Back to the default if face to face turned it on earlier.
            if session.allowHapticsAndSystemSoundsDuringRecording {
                try session.setAllowHapticsAndSystemSoundsDuringRecording(false)
            }
        }
    }

    static func useLoudspeaker(_ session: AVAudioSession) throws {
        try configure(session, loudspeaker: true)
    }

    static func forceSpeaker(_ session: AVAudioSession) {
        guard session.category == .playAndRecord else { return }
        let onSpeaker = session.currentRoute.outputs.contains { $0.portType == .builtInSpeaker }
        if !onSpeaker { try? session.overrideOutputAudioPort(.speaker) }
    }
}

/// The parts of `AVAudioSession` the capture setup touches (a fake in tests).
nonisolated protocol RecordingSession: AnyObject {
    func setCategory(_ category: AVAudioSession.Category, mode: AVAudioSession.Mode, options: AVAudioSession.CategoryOptions) throws
    func setAllowHapticsAndSystemSoundsDuringRecording(_ inValue: Bool) throws
    var allowHapticsAndSystemSoundsDuringRecording: Bool { get }
}

extension AVAudioSession: RecordingSession {}

enum MicrophonePermission {
    enum State { case undetermined, granted, denied }

    static func request() async -> Bool {
        await AVAudioApplication.requestRecordPermission()
    }

    /// Without asking: whether the system prompt would still appear.
    static var state: State {
        switch AVAudioApplication.shared.recordPermission {
        case .granted: .granted
        case .denied: .denied
        default: .undetermined
        }
    }
}

/// Microphone via AVAudioEngine. Keeps running in the background (the app
/// declares the `audio` background mode), so captions continue on lock screen.
nonisolated final class MicrophoneSource: AudioSource, @unchecked Sendable {
    private let engine = AVAudioEngine()
    private let lock = NSLock()
    private var converter: AVAudioConverter?
    private var onEvent: (@Sendable (AudioCaptureEvent) -> Void)?
    private var observers: [NSObjectProtocol] = []
    /// Face to face: the phone also speaks, always out of its own loudspeaker.
    private let loudspeaker: Bool

    init(loudspeaker: Bool = false) {
        self.loudspeaker = loudspeaker
    }

    func start(onEvent: @escaping @Sendable (AudioCaptureEvent) -> Void) throws {
        lock.withLock { self.onEvent = onEvent }

        let session = AVAudioSession.sharedInstance()
        try AudioRoute.configure(session, loudspeaker: loudspeaker)
        try session.setActive(true)
        if loudspeaker { AudioRoute.forceSpeaker(session) }

        try startEngine()

        let center = NotificationCenter.default
        if loudspeaker {
            // Headphones plugged in or AirPods connecting mid-conversation:
            // keep the voice on the loudspeaker.
            observers.append(center.addObserver(forName: AVAudioSession.routeChangeNotification, object: session, queue: nil) { _ in
                AudioRoute.forceSpeaker(session)
            })
        }
        observers += [
            center.addObserver(forName: AVAudioSession.interruptionNotification, object: session, queue: nil) { [weak self] note in
                self?.handleInterruption(note)
            },
            center.addObserver(forName: AVAudioSession.mediaServicesWereResetNotification, object: session, queue: nil) { [weak self] _ in
                self?.restartAfterReset()
            },
            // Input device changed (e.g. AirPods connected): formats change, rebuild the tap.
            center.addObserver(forName: .AVAudioEngineConfigurationChange, object: engine, queue: nil) { [weak self] _ in
                self?.restartAfterReset()
            },
        ]
    }

    func stop() {
        observers.forEach(NotificationCenter.default.removeObserver)
        observers = []
        engine.inputNode.removeTap(onBus: 0)
        engine.stop()
        lock.withLock { onEvent = nil }
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    }

    private func startEngine() throws {
        let input = engine.inputNode
        let inputFormat = input.outputFormat(forBus: 0)
        guard inputFormat.sampleRate > 0, inputFormat.channelCount > 0 else {
            throw NSError(domain: "Catchline", code: 1, userInfo: [NSLocalizedDescriptionKey: String(localized: "No microphone available")])
        }
        let converter = AVAudioConverter(from: inputFormat, to: StreamAudioFormat.pcm)
        lock.withLock { self.converter = converter }

        input.removeTap(onBus: 0)
        // ~100 ms buffers at 48 kHz.
        input.installTap(onBus: 0, bufferSize: 4800, format: inputFormat) { [weak self] buffer, _ in
            self?.convertAndEmit(buffer)
        }
        engine.prepare()
        try engine.start()
    }

    private func convertAndEmit(_ buffer: AVAudioPCMBuffer) {
        let (converter, emit) = lock.withLock { (self.converter, self.onEvent) }
        guard let converter, let emit else { return }
        let ratio = StreamAudioFormat.sampleRate / buffer.format.sampleRate
        let capacity = AVAudioFrameCount(Double(buffer.frameLength) * ratio) + 32
        guard let out = AVAudioPCMBuffer(pcmFormat: StreamAudioFormat.pcm, frameCapacity: capacity) else { return }

        var consumed = false
        var error: NSError?
        converter.convert(to: out, error: &error) { _, status in
            if consumed {
                status.pointee = .noDataNow
                return nil
            }
            consumed = true
            status.pointee = .haveData
            return buffer
        }
        if let error {
            emit(.failed(error.localizedDescription))
            return
        }
        guard out.frameLength > 0, let samples = out.int16ChannelData else { return }
        emit(.chunk(Data(bytes: samples[0], count: Int(out.frameLength) * 2)))
    }

    private func handleInterruption(_ note: Notification) {
        guard let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
              let type = AVAudioSession.InterruptionType(rawValue: raw) else { return }
        let emit = lock.withLock { onEvent }
        switch type {
        case .began:
            emit?(.interrupted)
        case .ended:
            restartAfterReset()
        @unknown default:
            break
        }
    }

    private func restartAfterReset() {
        let emit = lock.withLock { onEvent }
        guard emit != nil else { return } // stopped
        do {
            engine.stop()
            // Face to face: a media-services reset drops the session's settings
            // (loudspeaker route, haptics while recording); put them back.
            if loudspeaker { try AudioRoute.useLoudspeaker(AVAudioSession.sharedInstance()) }
            try AVAudioSession.sharedInstance().setActive(true)
            if loudspeaker { AudioRoute.forceSpeaker(AVAudioSession.sharedInstance()) }
            try startEngine()
            emit?(.resumed)
        } catch {
            emit?(.failed(error.localizedDescription))
        }
    }
}

#if DEBUG
/// Plays a file into the pipeline at real-time pace, looping. For simulator
/// tests (the Mac mini has no microphone).
nonisolated final class FileSource: AudioSource, @unchecked Sendable {
    private let url: URL
    private let loudspeaker: Bool
    private var task: Task<Void, Never>?

    init(path: String, loudspeaker: Bool = false) {
        url = URL(fileURLWithPath: path)
        self.loudspeaker = loudspeaker
    }

    func start(onEvent: @escaping @Sendable (AudioCaptureEvent) -> Void) throws {
        if loudspeaker {
            // Face to face in the simulator: playback needs an active session.
            let session = AVAudioSession.sharedInstance()
            try AudioRoute.useLoudspeaker(session)
            try session.setActive(true)
        }
        let file = try AVAudioFile(forReading: url)
        guard let converter = AVAudioConverter(from: file.processingFormat, to: StreamAudioFormat.pcm),
              let source = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length))
        else { throw NSError(domain: "Catchline", code: 2) }
        try file.read(into: source)

        let capacity = AVAudioFrameCount(Double(source.frameLength) * StreamAudioFormat.sampleRate / source.format.sampleRate) + 64
        let pcm = AVAudioPCMBuffer(pcmFormat: StreamAudioFormat.pcm, frameCapacity: capacity)!
        var fed = false
        converter.convert(to: pcm, error: nil) { _, status in
            if fed { status.pointee = .endOfStream; return nil }
            fed = true
            status.pointee = .haveData
            return source
        }
        let all = Data(bytes: pcm.int16ChannelData![0], count: Int(pcm.frameLength) * 2)

        task = Task.detached {
            let chunkBytes = Int(StreamAudioFormat.sampleRate / 10) * 2 // 100 ms
            var offset = 0
            while !Task.isCancelled {
                let end = min(offset + chunkBytes, all.count)
                onEvent(.chunk(all.subdata(in: offset..<end)))
                offset = end == all.count ? 0 : end
                try? await Task.sleep(for: .milliseconds(100))
            }
        }
    }

    func stop() {
        task?.cancel()
        task = nil
    }
}
#endif
