@preconcurrency import AVFoundation
import Foundation
import Testing
import UIKit
@testable import Catchline

// 2.0.2: a new AVSpeechSynthesizer needs ~0.7 s to load its voice on an
// iPhone, for every sentence; one that has it loaded answers in ~0.1 s. So
// they are kept and used again.

/// A synthesizer driven by the test. Like the real one, a second `write` cuts
/// the first one off (its callback is never called again).
@MainActor
private final class FakeSynthesizer: VoiceSynthesizer {
    enum Behaviour { case finishes, waits, silent }
    var behaviour: Behaviour
    var writes: [String] = []
    var stops = 0
    private var current: (@Sendable (AVAudioBuffer) -> Void)?

    init(_ behaviour: Behaviour) { self.behaviour = behaviour }

    func write(_ text: String, voice: AVSpeechSynthesisVoice?, buffer: @escaping @Sendable (AVAudioBuffer) -> Void) {
        writes.append(text)
        current = buffer
        switch behaviour {
        case .finishes: finish()
        case .waits, .silent: break
        }
    }

    func stop() {
        stops += 1
        current = nil
    }

    /// Delivers one piece of audio and the end marker.
    func finish() {
        current?(Self.audio(frames: 480))
        current?(Self.audio(frames: 0))
        current = nil
    }

    private static func audio(frames: AVAudioFrameCount) -> AVAudioPCMBuffer {
        let buffer = AVAudioPCMBuffer(pcmFormat: SpeechAudioFormat.pcm, frameCapacity: 480)!
        buffer.frameLength = frames
        return buffer
    }
}

/// Voice lookups, from whatever thread they happen on.
nonisolated private final class Lookups: @unchecked Sendable {
    private let lock = NSLock()
    private var _log: [String] = []
    var log: [String] { lock.withLock { _log } }
    func note(_ language: String) {
        lock.withLock { _log.append("\(language) \(Thread.isMainThread ? "main" : "background")") }
    }
}

@MainActor
private final class Rig {
    var made: [FakeSynthesizer] = []
    /// What the next synthesizers do (then `.finishes`).
    var next: [FakeSynthesizer.Behaviour] = []
    let lookups = Lookups()
    private(set) var engine: SystemSpeechEngine!

    init() {
        let lookups = lookups
        engine = SystemSpeechEngine(makeSynthesizer: { [unowned self] in
            let synthesizer = FakeSynthesizer(next.isEmpty ? .finishes : next.removeFirst())
            made.append(synthesizer)
            return synthesizer
        }, findVoice: { language in
            lookups.note(language)
            return nil
        })
        engine.firstBufferTimeout = .milliseconds(400)
        engine.knownVoiceTimeout = .milliseconds(100)
    }

    /// Says it and waits for the end: bytes of audio, or nil if it failed.
    func say(_ text: String, _ language: String = "es") async -> Int? {
        var bytes = 0
        do { for try await chunk in engine.synthesize(text, language: language) { bytes += chunk.count } } catch { return nil }
        return bytes
    }
}

@MainActor
struct SystemSpeechEngineTests {
    @Test func theNextSentenceUsesTheSameSynthesizer() async {
        let rig = Rig()
        #expect(await rig.say("Hola") == 960)
        #expect(await rig.say("Adiós") == 960)
        #expect(rig.made.count == 1)
        #expect(rig.made[0].writes == ["Hola", "Adiós"])
    }

    /// The press loads the voice; the sentence gets that synthesizer.
    @Test func aPreparedVoiceIsTheOneThatSpeaks() async {
        let rig = Rig()
        rig.engine.prepare(language: "es")
        rig.engine.prepare(language: "es") // every press asks: once is enough
        try? await Task.sleep(for: .milliseconds(50))
        let warmUp = SystemSpeechEngine.warmUpText(for: "es")
        #expect(rig.made.map(\.writes) == [[warmUp]])
        #expect(await rig.say("Hola") == 960)
        #expect(rig.made.map(\.writes) == [[warmUp, "Hola"]])
        rig.engine.prepare(language: "es")
        try? await Task.sleep(for: .milliseconds(50))
        #expect(rig.made.map(\.writes) == [[warmUp, "Hola"]]) // still loaded
    }

    /// Released before the voice had loaded: the sentence takes that
    /// synthesizer over, and only waits for the rest.
    @Test func aSentenceDoesntWaitForThePreparationToEnd() async {
        let rig = Rig()
        rig.next = [.waits]
        rig.engine.prepare(language: "es")
        try? await Task.sleep(for: .milliseconds(30))
        #expect(rig.made[0].writes.count == 1) // still loading
        rig.made[0].behaviour = .finishes
        #expect(await rig.say("Hola") == 960)
        #expect(rig.made.count == 1)
    }

    /// The voice warms up on a real sentence in its language: one of the
    /// app's own. (If that text is reworded, `warmUpText` must follow.)
    @Test func warmsUpOnARealSentence() {
        #expect(SystemSpeechEngine.warmUpText(for: "es").hasPrefix("Mantén pulsada la barra"))
        #expect(SystemSpeechEngine.warmUpText(for: "zh").hasPrefix("说话时按住"))
        #expect(SystemSpeechEngine.warmUpText(for: "pt").hasPrefix("Segure a barra"))
        #expect(SystemSpeechEngine.warmUpText(for: "en").hasPrefix("Hold the bar"))
        #expect(SystemSpeechEngine.warmUpText(for: "nl") == "1") // not translated: still loads the voice
    }

    /// Two sentences at once (one finished while the bar is held, the rest
    /// after the release): neither cuts the other one off.
    @Test func overlappingSentencesGetASynthesizerEach() async {
        let rig = Rig()
        rig.next = [.waits]
        async let first = rig.say("Hola.")
        try? await Task.sleep(for: .milliseconds(50))
        #expect(await rig.say("¿Dónde está la estación?") == 960)
        #expect(rig.made.count == 2)
        rig.made[0].behaviour = .finishes
        rig.made[0].finish()
        #expect(await first == 960)
        // Both are kept for later.
        #expect(await rig.say("Gracias") == 960)
        #expect(rig.made.count == 2)
    }

    /// iOS can end its speech service behind our back: a synthesizer that
    /// worked and now stays silent is replaced, the sentence is still said.
    @Test func aSynthesizerThatWentSilentIsReplacedWithinTheSentence() async {
        let rig = Rig()
        #expect(await rig.say("Hola") == 960)
        rig.made[0].behaviour = .silent
        #expect(await rig.say("Adiós") == 960)
        #expect(rig.made.map(\.writes) == [["Hola", "Adiós"], ["Adiós"]])
        #expect(await rig.say("Gracias") == 960)
        #expect(rig.made[0].writes.count == 2) // never used again
        #expect(rig.made.count == 2)
    }

    /// No voice at all still ends in time, with an error (the row's speaker
    /// can retry).
    @Test func noVoiceAtAllFailsInTime() async {
        let rig = Rig()
        rig.next = [.silent]
        let began = Date.now
        #expect(await rig.say("Hola") == nil)
        #expect(Date.now.timeIntervalSince(began) < 2)
        #expect(await rig.say("Hola") == 960) // with a new one
        #expect(rig.made.count == 2)
    }

    @Test func cancellingASentenceStopsOnlyItsOwnSynthesizer() async {
        let rig = Rig()
        rig.next = [.waits, .waits]
        let stream = rig.engine.synthesize("Uno", language: "es")
        let cancelled = Task { for try await _ in stream {} }
        async let other = rig.say("Dos")
        try? await Task.sleep(for: .milliseconds(50))
        cancelled.cancel()
        try? await Task.sleep(for: .milliseconds(50))
        let one = rig.made.first { $0.writes == ["Uno"] }, two = rig.made.first { $0.writes == ["Dos"] }
        #expect(one?.stops == 1)
        #expect(two?.stops == 0)
        two?.finish()
        #expect(await other == 960)
        // The one that was cut short isn't used again.
        #expect(await rig.say("Tres") == 960)
        #expect(two?.writes == ["Dos", "Tres"])
    }

    /// Going through the installed voices froze the screen for ~0.1 s.
    @Test func voicesAreLookedUpOncePerLanguageOffTheMainThread() async {
        let rig = Rig()
        rig.engine.prepare(language: "es")
        _ = await rig.say("Hola")
        _ = await rig.say("Adiós")
        _ = await rig.say("こんにちは", "ja")
        #expect(rig.lookups.log == ["es background", "ja background"])
    }

    @Test func comingBackFromTheBackgroundStartsAfresh() async {
        let rig = Rig()
        _ = await rig.say("Hola")
        NotificationCenter.default.post(name: UIApplication.didEnterBackgroundNotification, object: nil)
        try? await Task.sleep(for: .milliseconds(50))
        _ = await rig.say("Adiós")
        #expect(rig.made.map(\.writes) == [["Hola"], ["Adiós"]])
    }
}

@MainActor
struct ColdPressVoiceTests {
    /// The voice loads while the microphone opens and the user speaks, not
    /// after the session is up.
    @Test func thePressLoadsAKnownLanguagesVoiceRightAway() async {
        let rig = ColdStartRig(their: "es")
        rig.startDelay = .milliseconds(500)
        rig.f2f.press()
        try? await Task.sleep(for: .milliseconds(50))
        #expect(!rig.captioner.isRunning)
        #expect(rig.engine.prepares == 1)
    }

    /// Switching to face to face already loads it: the first sentence
    /// doesn't wait, even after a short press.
    @Test func enteringFaceToFaceLoadsTheVoiceWithoutListening() async {
        let rig = ColdStartRig(their: "es")
        await rig.f2f.switchMode(to: .faceToFace)
        #expect(rig.engine.prepares == 1)
        #expect(rig.starts.isEmpty) // no microphone
        await rig.f2f.switchMode(to: .captions)
        #expect(rig.engine.prepares == 1) // captions never speak
    }

    @Test func withTheirLanguageUnknownThereIsNothingToLoad() async {
        let rig = ColdStartRig(their: Language.auto)
        rig.f2f.press()
        for _ in 0..<100 where !rig.captioner.isRunning { try? await Task.sleep(for: .milliseconds(10)) }
        #expect(rig.engine.prepares == 0)
    }
}
