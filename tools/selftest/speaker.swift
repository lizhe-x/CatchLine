// The Mac's voice in the device self-test (phase 2, docs/selftest/README.md).
//
// Plays the speech clips out of one output device at precise times, so the
// iPhone next to the Mac hears them when the scenario says. It picks the
// device by name (by default the Mac mini's own speaker, wherever the system
// output goes) and never changes the system's output device.
//
//   selftest-speaker devices                       output devices: name, volume, muted
//   selftest-speaker volume <device>               "<volume 0…1 or -> <muted 0/1 or ->"
//   selftest-speaker volume <device> <0…1> <0|1>   set volume and mute
//   selftest-speaker capturing                     apps using a microphone right now (a call?), one per line
//   selftest-speaker serve <device>                commands on stdin, one per line:
//       play <id> <wav> <at_ns>   at_ns: when the file's first sample should be heard,
//                                 in ns on the Mac's monotonic clock (CLOCK_UPTIME_RAW =
//                                 mach_absolute_time; Python: time.clock_gettime_ns(CLOCK_UPTIME_RAW))
//     answers on stdout:
//       ready <latency_ns> <now_ns>
//       ok <id> <start_ns>        when it will be heard (later than asked if too soon)
//       done <id> <now_ns>        the last sample went out
//       error <id> <message>
//
// Build: swiftc -O -swift-version 5 speaker.swift -o selftest-speaker (run.sh does it).
import AVFoundation
import CoreAudio
import Foundation

func nowNs() -> UInt64 { clock_gettime_nsec_np(CLOCK_UPTIME_RAW) }

func say(_ line: String) {
    FileHandle.standardOutput.write((line + "\n").data(using: .utf8)!)
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(1)
}

// MARK: - Devices

func property<T>(_ id: AudioObjectID, _ selector: AudioObjectPropertySelector, scope: AudioObjectPropertyScope = kAudioObjectPropertyScopeGlobal,
                 element: AudioObjectPropertyElement = kAudioObjectPropertyElementMain, _ initial: T) -> T? {
    var address = AudioObjectPropertyAddress(mSelector: selector, mScope: scope, mElement: element)
    guard AudioObjectHasProperty(id, &address) else { return nil }
    var value = initial
    var size = UInt32(MemoryLayout<T>.size)
    let status = AudioObjectGetPropertyData(id, &address, 0, nil, &size, &value)
    return status == noErr ? value : nil
}

func name(of id: AudioDeviceID) -> String {
    var address = AudioObjectPropertyAddress(mSelector: kAudioObjectPropertyName, mScope: kAudioObjectPropertyScopeGlobal,
                                             mElement: kAudioObjectPropertyElementMain)
    var name: Unmanaged<CFString>?
    var size = UInt32(MemoryLayout<Unmanaged<CFString>?>.size)
    guard AudioObjectGetPropertyData(id, &address, 0, nil, &size, &name) == noErr, let name else { return "?" }
    return name.takeRetainedValue() as String
}

func outputChannels(_ id: AudioDeviceID) -> Int {
    var address = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyStreamConfiguration, mScope: kAudioObjectPropertyScopeOutput,
                                             mElement: kAudioObjectPropertyElementMain)
    var size: UInt32 = 0
    guard AudioObjectGetPropertyDataSize(id, &address, 0, nil, &size) == noErr, size > 0 else { return 0 }
    let raw = UnsafeMutableRawPointer.allocate(byteCount: Int(size), alignment: MemoryLayout<AudioBufferList>.alignment)
    defer { raw.deallocate() }
    guard AudioObjectGetPropertyData(id, &address, 0, nil, &size, raw) == noErr else { return 0 }
    let list = UnsafeMutableAudioBufferListPointer(raw.assumingMemoryBound(to: AudioBufferList.self))
    return list.reduce(0) { $0 + Int($1.mNumberChannels) }
}

func outputDevices() -> [AudioDeviceID] {
    var address = AudioObjectPropertyAddress(mSelector: kAudioHardwarePropertyDevices, mScope: kAudioObjectPropertyScopeGlobal,
                                             mElement: kAudioObjectPropertyElementMain)
    var size: UInt32 = 0
    AudioObjectGetPropertyDataSize(AudioObjectID(kAudioObjectSystemObject), &address, 0, nil, &size)
    var ids = [AudioDeviceID](repeating: 0, count: Int(size) / MemoryLayout<AudioDeviceID>.size)
    AudioObjectGetPropertyData(AudioObjectID(kAudioObjectSystemObject), &address, 0, nil, &size, &ids)
    return ids.filter { outputChannels($0) > 0 }
}

func device(named wanted: String) -> AudioDeviceID {
    let all = outputDevices()
    if let exact = all.first(where: { name(of: $0) == wanted }) { return exact }
    if let partial = all.first(where: { name(of: $0).localizedCaseInsensitiveContains(wanted) }) { return partial }
    fail("no output device named \(wanted); have: \(all.map(name(of:)).joined(separator: ", "))")
}

/// Bundle ids of the processes that capture audio right now.
func capturingApps() -> [String] {
    let system = AudioObjectID(kAudioObjectSystemObject)
    var address = AudioObjectPropertyAddress(mSelector: kAudioHardwarePropertyProcessObjectList, mScope: kAudioObjectPropertyScopeGlobal,
                                             mElement: kAudioObjectPropertyElementMain)
    var size: UInt32 = 0
    guard AudioObjectGetPropertyDataSize(system, &address, 0, nil, &size) == noErr, size > 0 else { return [] }
    var ids = [AudioObjectID](repeating: 0, count: Int(size) / MemoryLayout<AudioObjectID>.size)
    guard AudioObjectGetPropertyData(system, &address, 0, nil, &size, &ids) == noErr else { return [] }
    return ids.filter { property($0, kAudioProcessPropertyIsRunningInput, UInt32(0)) == 1 }.map { id in
        var name: Unmanaged<CFString>?
        var length = UInt32(MemoryLayout<Unmanaged<CFString>?>.size)
        var bundle = AudioObjectPropertyAddress(mSelector: kAudioProcessPropertyBundleID, mScope: kAudioObjectPropertyScopeGlobal,
                                                mElement: kAudioObjectPropertyElementMain)
        guard AudioObjectGetPropertyData(id, &bundle, 0, nil, &length, &name) == noErr, let name else { return "unknown app" }
        let text = name.takeRetainedValue() as String
        return text.isEmpty ? "unknown app" : text
    }
}

/// Main element first, else channel 1 (some devices only have per-channel volume).
func volumeElements(_ id: AudioDeviceID) -> [AudioObjectPropertyElement] {
    for candidate in [[kAudioObjectPropertyElementMain], [1, 2]] as [[AudioObjectPropertyElement]] {
        var address = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyVolumeScalar, mScope: kAudioObjectPropertyScopeOutput,
                                                 mElement: candidate[0])
        if AudioObjectHasProperty(id, &address) { return candidate }
    }
    return []
}

func volume(_ id: AudioDeviceID) -> (Float32?, UInt32?) {
    let elements = volumeElements(id)
    let scalar = elements.first.flatMap { property(id, kAudioDevicePropertyVolumeScalar, scope: kAudioObjectPropertyScopeOutput, element: $0, Float32(0)) }
    let muted = property(id, kAudioDevicePropertyMute, scope: kAudioObjectPropertyScopeOutput, UInt32(0))
    return (scalar, muted)
}

func setVolume(_ id: AudioDeviceID, _ value: Float32, muted: UInt32) {
    for element in volumeElements(id) {
        var address = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyVolumeScalar, mScope: kAudioObjectPropertyScopeOutput, mElement: element)
        var v = value
        AudioObjectSetPropertyData(id, &address, 0, nil, UInt32(MemoryLayout<Float32>.size), &v)
    }
    var address = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyMute, mScope: kAudioObjectPropertyScopeOutput,
                                             mElement: kAudioObjectPropertyElementMain)
    if AudioObjectHasProperty(id, &address) {
        var m = muted
        AudioObjectSetPropertyData(id, &address, 0, nil, UInt32(MemoryLayout<UInt32>.size), &m)
    }
}

/// Device + stream latency, safety offset and one IO buffer, in ns.
func deviceLatencyNs(_ id: AudioDeviceID) -> UInt64 {
    let rate = property(id, kAudioDevicePropertyNominalSampleRate, Float64(48000)) ?? 48000
    let latency = property(id, kAudioDevicePropertyLatency, scope: kAudioObjectPropertyScopeOutput, UInt32(0)) ?? 0
    let safety = property(id, kAudioDevicePropertySafetyOffset, scope: kAudioObjectPropertyScopeOutput, UInt32(0)) ?? 0
    let buffer = property(id, kAudioDevicePropertyBufferFrameSize, UInt32(512)) ?? 512
    var stream: UInt32 = 0
    var address = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyStreams, mScope: kAudioObjectPropertyScopeOutput,
                                             mElement: kAudioObjectPropertyElementMain)
    var size: UInt32 = 0
    if AudioObjectGetPropertyDataSize(id, &address, 0, nil, &size) == noErr, size >= UInt32(MemoryLayout<AudioStreamID>.size) {
        var streams = [AudioStreamID](repeating: 0, count: Int(size) / MemoryLayout<AudioStreamID>.size)
        if AudioObjectGetPropertyData(id, &address, 0, nil, &size, &streams) == noErr, let first = streams.first {
            stream = property(first, kAudioStreamPropertyLatency, UInt32(0)) ?? 0
        }
    }
    let frames = Double(latency + safety + buffer + stream)
    return UInt64(frames / rate * 1e9)
}

// MARK: - Player

final class Speaker {
    let engine = AVAudioEngine()
    let player = AVAudioPlayerNode()
    let format = AVAudioFormat(standardFormatWithSampleRate: 16_000, channels: 1)!
    let latencyNs: UInt64
    var cache: [String: AVAudioPCMBuffer] = [:]
    let queue = DispatchQueue(label: "speaker")

    init(device id: AudioDeviceID) {
        guard let unit = engine.outputNode.audioUnit else { fail("no output audio unit") }
        var device = id
        let status = AudioUnitSetProperty(unit, kAudioOutputUnitProperty_CurrentDevice, kAudioUnitScope_Global, 0, &device,
                                          UInt32(MemoryLayout<AudioDeviceID>.size))
        guard status == noErr else { fail("couldn't select the output device (\(status))") }
        engine.attach(player)
        engine.connect(player, to: engine.mainMixerNode, format: format)
        engine.prepare()
        do { try engine.start() } catch { fail("engine: \(error)") }
        player.play()
        // The engine's own figure can leave out the device (1.2 ms vs. 16 ms on the
        // Mac mini's speaker): take the larger. The phone checks it (clip.heard).
        latencyNs = max(UInt64(max(0, engine.outputNode.presentationLatency) * 1e9), deviceLatencyNs(id))
    }

    func load(_ path: String) -> AVAudioPCMBuffer? {
        if let buffer = cache[path] { return buffer }
        guard let file = try? AVAudioFile(forReading: URL(fileURLWithPath: path)),
              file.processingFormat.sampleRate == 16_000, file.processingFormat.channelCount == 1,
              let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(file.length)),
              (try? file.read(into: buffer)) != nil else { return nil }
        cache[path] = buffer
        return buffer
    }

    func play(id: String, path: String, atNs: UInt64) {
        guard let buffer = load(path) else { return say("error \(id) can't read \(path) (16 kHz mono WAV)") }
        // A start that's already (nearly) past plays as soon as it can: 30 ms of slack to schedule.
        let earliest = nowNs() + latencyNs + 30_000_000
        let start = max(atNs, earliest)
        let renderAt = AVAudioTime(hostTime: AVAudioTime.hostTime(forSeconds: Double(start - latencyNs) / 1e9))
        player.scheduleBuffer(buffer, at: renderAt, options: [], completionCallbackType: .dataPlayedBack) { _ in
            say("done \(id) \(nowNs())")
        }
        say("ok \(id) \(start)")
    }
}

// MARK: - Main

setvbuf(stdout, nil, _IOLBF, 0)
let args = CommandLine.arguments
guard args.count >= 2 else { fail("usage: selftest-speaker devices | volume <device> [v m] | capturing | serve <device>") }
switch args[1] {
case "devices":
    for id in outputDevices() {
        let (v, m) = volume(id)
        print("\(name(of: id))\t\(v.map { String(format: "%.2f", $0) } ?? "-")\t\(m.map(String.init) ?? "-")\t\(deviceLatencyNs(id) / 1_000_000) ms")
    }
case "volume":
    guard args.count >= 3 else { fail("volume <device> [<0…1> <0|1>]") }
    let id = device(named: args[2])
    if args.count >= 5, let v = Float32(args[3]), let m = UInt32(args[4]) { setVolume(id, v, muted: m) }
    let (v, m) = volume(id)
    print("\(v.map { String(format: "%.3f", $0) } ?? "-") \(m.map(String.init) ?? "-")")
case "capturing":
    capturingApps().forEach { print($0) }
case "serve":
    guard args.count >= 3 else { fail("serve <device>") }
    let speaker = Speaker(device: device(named: args[2]))
    say("ready \(speaker.latencyNs) \(nowNs())")
    while let line = readLine() {
        let parts = line.split(separator: " ", maxSplits: 3).map(String.init)
        if parts.first == "play", parts.count == 4, let at = UInt64(parts[3]) {
            speaker.queue.sync { speaker.play(id: parts[1], path: parts[2], atNs: at) }
        } else if parts.first == "quit" {
            break
        } else {
            say("error - bad command: \(line)")
        }
    }
    speaker.engine.stop()
default:
    fail("unknown command \(args[1])")
}
