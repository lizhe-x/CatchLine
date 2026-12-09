import SwiftUI
import UIKit

/// After the user spoke before the other person's language was known:
/// "Which language should I say it in?" (F2F-02).
struct QuickLanguagePicker: View {
    let original: String
    let myLanguage: String
    let recent: String
    var onPick: (String) -> Void
    var onCancel: () -> Void

    var body: some View {
        NavigationStack {
            List {
                Section {
                    Text(original.trimmingCharacters(in: .whitespacesAndNewlines))
                        .font(.body)
                        .foregroundStyle(.secondary)
                } header: {
                    Text("Say this in…")
                }
                Section {
                    // The same rows and order as the language sheet, minus Auto.
                    TheirLanguageRows(
                        selection: Binding(get: { "" }, set: { onPick($0) }),
                        myLanguage: myLanguage,
                        recent: recent,
                        allowsAuto: false
                    )
                } footer: {
                    Text("CatchLine remembers it for next time. You can change it at the top of the screen.")
                }
            }
            .navigationTitle("Their language")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel", action: onCancel)
                }
            }
            .accessibilityIdentifier("quickPicker")
        }
        .presentationDetents([.medium, .large])
    }
}

/// The bottom talk bar (F2F-04): hold, speak, release; slide off to cancel.
///
/// Touches come straight from UIKit (`touchesBegan`), and the pressed look
/// and haptic are applied right there, before the audio logic runs; nothing
/// waits for the 0.3 s rule, the stream or the voice.
struct TalkBar: View {
    /// Fixed: a full-width thumb target that leaves the screen to the captions.
    static let height: CGFloat = 110

    @Environment(FaceToFace.self) private var faceToFace
    @State private var pad = TalkPad()
    @State private var haptics = TalkHaptics()
    /// Briefly shows "Cancelled" after a slide-off release.
    @State private var cancelledAt: Date?

    @Environment(Captioner.self) private var captioner
    /// Re-render when the shared language setting changes.
    @AppStorage(Prefs.sourceLang) private var pickedTheirLang = Language.auto
    @AppStorage(Prefs.targetLang) private var myLang = Language.systemTarget

    var body: some View {
        let state = shownState
        let their = faceToFace.theirLanguage
        let listening = captioner.isRunning
        let label = TalkBarLabel.make(
            state,
            cancelled: cancelledAt != nil,
            theirLanguage: their == Language.auto ? nil : Language(code: their).inlineName,
            listening: listening,
            connecting: faceToFace.isConnecting,
            opening: faceToFace.isOpeningMicrophone
        )
        ZStack {
            RoundedRectangle(cornerRadius: 22, style: .continuous)
                .fill(fill(state))
            HStack(spacing: 12) {
                if state == .preparing {
                    ProgressView().tint(.white)
                } else {
                    Image(systemName: label.icon)
                        .font(.title2.weight(.semibold))
                        .symbolEffect(.variableColor.iterative, isActive: state == .holding || state == .speaking)
                }
                VStack(alignment: .leading, spacing: 2) {
                    // Line 1 never truncates; line 2 may shrink and wrap.
                    Text(label.title)
                        .font(.title3.weight(.bold))
                        .lineLimit(1)
                        .minimumScaleFactor(0.6)
                    if let subtitle = label.subtitle {
                        Text(subtitle)
                            .font(.subheadline.weight(.medium))
                            .lineLimit(2)
                            .minimumScaleFactor(0.7)
                            .opacity(0.9)
                    }
                }
            }
            .foregroundStyle(.white)
            .padding(.horizontal, 16)
            TalkTouchArea(
                onDown: touchDown,
                onMove: touchMoved,
                onUp: touchUp,
                onSystemCancel: systemCancel
            )
        }
        .frame(maxWidth: .infinity)
        .frame(height: Self.height)
        .scaleEffect(pad.look == .pressed ? 0.97 : 1)
        .onAppear { haptics.prepare() }
        .onChange(of: faceToFace.isOpeningMicrophone) { _, opening in
            // The microphone took a while: a tick says "now".
            if !opening, shownState == .holding { haptics.play(.edge) }
        }
        .accessibilityElement()
        .accessibilityLabel(Text(verbatim: label.subtitle.map { "\(label.title), \($0)" } ?? label.title))
        .accessibilityHint(listening
            ? Text("Hold the bar while you speak. When you let go, it’s read aloud to them in their language.")
            : Text("Hold while you speak to start and have it read aloud in their language, or tap to just start listening."))
        .accessibilityAddTraits(.isButton)
        .accessibilityIdentifier("talkbar")
    }

    /// The system took the touch (e.g. the microphone permission prompt):
    /// no release tap, no "Cancelled", not an utterance.
    private func systemCancel() {
        _ = pad.touchUp(inside: true)
        faceToFace.touchCancelledBySystem()
    }

    /// The finger decides the look while it's down; the model after that.
    private var shownState: FaceToFace.TalkState {
        switch pad.look {
        // Held, but nothing listens (the microphone wouldn't open, the last
        // session is still finishing): don't claim it does.
        case .pressed: return faceToFace.talk == .idle ? .idle : .holding
        case .cancelArmed: return .cancelArmed
        case .idle:
            if faceToFace.talk == .holding || faceToFace.talk == .cancelArmed { return .idle }
            return faceToFace.talk
        }
    }

    private func touchDown(at date: Date) {
        #if DEBUG
        SelfTest.mark("bar.down", ["late_ms": (Date.now.timeIntervalSince(date) * 1000).rounded()])
        #endif
        haptics.play(pad.touchDown())
        cancelledAt = nil
        faceToFace.press(at: date)
    }

    private func touchMoved(_ inside: Bool) {
        if let haptic = pad.touchMoved(inside: inside) { haptics.play(haptic) }
        faceToFace.move(inside: inside)
    }

    private func touchUp(_ inside: Bool, at date: Date) {
        #if DEBUG
        SelfTest.mark("bar.up", ["inside": inside, "late_ms": (Date.now.timeIntervalSince(date) * 1000).rounded()])
        #endif
        let haptic = pad.touchUp(inside: inside)
        haptics.play(haptic)
        if haptic == .cancel {
            let now = Date.now
            cancelledAt = now
            Task {
                try? await Task.sleep(for: .milliseconds(900))
                if cancelledAt == now { cancelledAt = nil }
            }
        }
        faceToFace.release(inside: inside, at: date)
    }

    private func fill(_ state: FaceToFace.TalkState) -> Color {
        if cancelledAt != nil, state == .idle { return .gray }
        switch state {
        case .idle: return .accentColor
        case .holding: return .red
        case .cancelArmed: return .gray
        case .preparing, .speaking: return .orange
        }
    }

}

/// Prepared feedback generators, kept for the life of the bar so the first
/// tap isn't late (an unprepared Taptic Engine can lag noticeably).
@MainActor
final class TalkHaptics {
    private let press = UIImpactFeedbackGenerator(style: .heavy)
    private let release = UIImpactFeedbackGenerator(style: .light)
    private let edge = UISelectionFeedbackGenerator()
    private let cancel = UINotificationFeedbackGenerator()

    func prepare() {
        press.prepare()
        release.prepare()
        edge.prepare()
        cancel.prepare()
    }

    func play(_ haptic: TalkPad.Haptic) {
        switch haptic {
        case .press: press.impactOccurred()
        case .edge: edge.selectionChanged()
        case .release: release.impactOccurred()
        case .cancel: cancel.notificationOccurred(.warning)
        }
        prepare() // ready for the next one
    }
}

/// A plain UIView that reports touches as they happen: no gesture
/// recognizer in between, so touch-down isn't held back.
struct TalkTouchArea: UIViewRepresentable {
    /// When the finger touched (the touch's own time, not when it's handled).
    var onDown: (Date) -> Void
    var onMove: (Bool) -> Void
    /// Inside the bar?, and when the finger lifted.
    var onUp: (Bool, Date) -> Void
    var onSystemCancel: () -> Void = {}

    func makeUIView(context: Context) -> TouchView {
        let view = TouchView()
        view.backgroundColor = .clear
        view.isMultipleTouchEnabled = false
        view.isAccessibilityElement = false
        return view
    }

    func updateUIView(_ view: TouchView, context: Context) {
        view.onDown = onDown
        view.onMove = onMove
        view.onUp = onUp
        view.onSystemCancel = onSystemCancel
    }

    final class TouchView: UIView {
        var onDown: (Date) -> Void = { _ in }
        var onMove: (Bool) -> Void = { _ in }
        var onUp: (Bool, Date) -> Void = { _, _ in }
        var onSystemCancel: () -> Void = {}
        private var tracking: UITouch?
        /// Where the bar was when the finger touched it (in the window). The
        /// first press makes the Stop button appear next to the bar, which gets
        /// narrower under the finger: one that didn't move hasn't slid off.
        private var pressedFrame = CGRect.null

        /// A touch's timestamp (seconds since boot) as a date.
        private static func date(of touch: UITouch) -> Date {
            let age = ProcessInfo.processInfo.systemUptime - touch.timestamp
            return Date.now.addingTimeInterval(-max(0, age))
        }

        override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
            guard tracking == nil, let touch = touches.first else { return }
            tracking = touch
            pressedFrame = convert(bounds, to: nil)
            onDown(Self.date(of: touch))
        }

        override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
            guard let tracking, touches.contains(tracking) else { return }
            onMove(isInside(tracking))
        }

        override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) {
            guard let tracking, touches.contains(tracking) else { return }
            self.tracking = nil
            onUp(isInside(tracking), Self.date(of: tracking))
        }

        override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) {
            guard let tracking, touches.contains(tracking) else { return }
            self.tracking = nil
            onSystemCancel() // the system took the touch (an alert, a call)
        }

        /// A little slack so a thumb wobble doesn't cancel.
        private func isInside(_ touch: UITouch) -> Bool {
            pressedFrame.insetBy(dx: -24, dy: -24).contains(touch.location(in: nil))
        }
    }
}

/// One sentence, as big as the screen allows, for the other person to read
/// (F2F-06). Tap anywhere to close; the microphone keeps listening.
struct FullScreenSentence: View {
    let sentence: FaceToFace.Sentence
    @Environment(FaceToFace.self) private var faceToFace
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        ZStack(alignment: .bottom) {
            Color(.systemBackground).ignoresSafeArea()
            Text(sentence.text.trimmingCharacters(in: .whitespacesAndNewlines))
                .font(.system(size: 300, weight: .bold))
                .minimumScaleFactor(0.01)
                .multilineTextAlignment(.center)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .padding(.horizontal, 20)
                .padding(.top, 24)
                .padding(.bottom, 110)
            let playing = faceToFace.isPlaying(sentence)
            Button {
                faceToFace.toggle(sentence)
            } label: {
                Label(playing ? LocalizedStringKey("Stop") : LocalizedStringKey("Play Again"), systemImage: SpeakerButton.symbol(playing: playing))
                    .font(.title3.weight(.semibold))
                    .padding(.horizontal, 24)
                    .padding(.vertical, 14)
            }
            .buttonStyle(.borderedProminent)
            .clipShape(.capsule)
            .padding(.bottom, 24)
        }
        .contentShape(.rect)
        .onTapGesture { dismiss() }
        .accessibilityAction(named: Text("Close")) { dismiss() }
        .accessibilityIdentifier("fullscreen")
        .onAppear { UIApplication.shared.isIdleTimerDisabled = true }
    }
}

#if DEBUG
/// Debug builds: switch the face-to-face voice and see the last measured
/// release → first sound time (for the on-device comparison).
struct SpeechEngineDebugSection: View {
    @AppStorage(Prefs.speechEngine) private var engine = AppConfig.defaultSpeechEngine.rawValue
    @Environment(FaceToFace.self) private var faceToFace

    var body: some View {
        Section {
            Picker(selection: $engine) {
                Text(verbatim: "Soniox TTS").tag(SpeechEngineKind.soniox.rawValue)
                Text(verbatim: "AVSpeechSynthesizer").tag(SpeechEngineKind.system.rawValue)
            } label: {
                Text(verbatim: "Voice engine")
            }
            if let latency = faceToFace.lastLatency {
                LabeledContent {
                    Text(verbatim: "\(Int(latency * 1000)) ms (\(faceToFace.lastEngine?.rawValue ?? "?"))")
                        .monospacedDigit()
                } label: {
                    Text(verbatim: "Release → first sound")
                }
            }
            Button {
                faceToFace.resetTips()
            } label: {
                Text(verbatim: "Reset face-to-face tips")
            }
        } header: {
            Text(verbatim: "Face to Face (Debug)")
        }
    }
}
#endif

/// "Too noisy to hear? Tap here … You can also double-tap the sentence." An inline
/// callout under a row, pointing up at its full-screen button (F2F-06). Not
/// a popover: nothing is covered or blocked, the talk bar keeps working.
struct FullScreenTipView: View {
    /// Tapping the callout itself also opens full screen.
    var onOpen: () -> Void
    var onDismiss: () -> Void

    var body: some View {
        VStack(alignment: .trailing, spacing: 0) {
            // Arrow under the full-screen button (the rightmost 44 pt button).
            Image(systemName: "arrowtriangle.up.fill")
                .font(.caption)
                .foregroundStyle(.tint)
                .frame(width: 44)
                .padding(.bottom, -3)
            HStack(alignment: .top, spacing: 10) {
                Image(systemName: "arrow.up.left.and.arrow.down.right")
                    .font(.headline)
                VStack(alignment: .leading, spacing: 2) {
                    Text("Too noisy to hear?")
                        .font(.subheadline.weight(.semibold))
                    Text("Tap here to show this sentence full screen. You can also double-tap the sentence.")
                        .font(.subheadline)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .contentShape(.rect)
                .onTapGesture(perform: onOpen)
                Button(action: onDismiss) {
                    Image(systemName: "xmark")
                        .font(.footnote.weight(.bold))
                        .frame(width: 32, height: 32)
                }
                .buttonStyle(.borderless)
                .accessibilityLabel("Close")
            }
            .foregroundStyle(.white)
            .padding(.leading, 12)
            .padding(.vertical, 8)
            .padding(.trailing, 4)
            .background(.tint, in: .rect(cornerRadius: 12))
        }
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("fullscreenTip")
    }
}

/// What each mode is for (2026-12-07), as a mode's empty caption area:
/// icon, title, one line of what it's for, then how to start.
struct ModeEmptyState: View {
    let intro: ModeIntro
    let howTo: String

    var body: some View {
        VStack(spacing: 10) {
            Image(systemName: intro.icon)
                .font(.system(size: 40))
                .foregroundStyle(.tint)
            Text(intro.title)
                .font(.title3.weight(.semibold))
            Text(intro.body)
                .font(.subheadline)
                .foregroundStyle(.secondary)
            Text(howTo)
                .font(.subheadline.weight(.medium))
                .padding(.top, 6)
        }
        .multilineTextAlignment(.center)
        .padding(.horizontal, 32)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("emptyState.\(intro.mode.rawValue)")
    }
}

/// The one-time "what do you want to do?" card (2026-12-07): two large rows,
/// tap one to use that mode; close it to stay where you are.
struct ModeChooserCard: View {
    let current: CaptionMode
    var onChoose: (CaptionMode) -> Void
    @Environment(\.dismiss) private var dismiss
    /// Fits the widest icon (two people + waves) at every text size.
    @ScaledMetric(relativeTo: .title) private var iconWidth: CGFloat = 52

    var body: some View {
        NavigationStack {
            // Scrolls rather than squeezing: titles and bodies always wrap in
            // full (the English title was cut to "…in front o…" in a medium sheet).
            ScrollView {
                VStack(spacing: 12) {
                    ForEach(CaptionMode.allCases) { mode in
                        row(ModeIntro.of(mode))
                    }
                }
                .padding(16)
            }
            .navigationTitle("What do you want to do?")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Close") { dismiss() }
                }
            }
        }
        // Full height: both choices are visible at once on every iPhone,
        // even with the longest language and large text.
        .presentationDetents([.large])
    }

    private func row(_ intro: ModeIntro) -> some View {
        Button {
            onChoose(intro.mode)
        } label: {
            HStack(alignment: .top, spacing: 14) {
                Image(systemName: intro.icon)
                    .font(.title)
                    .foregroundStyle(.tint)
                    .frame(width: iconWidth) // grows with Dynamic Type: the wide icon never overlaps the title
                VStack(alignment: .leading, spacing: 4) {
                    Text(intro.title)
                        .font(.headline)
                        .foregroundStyle(.primary)
                        .fixedSize(horizontal: false, vertical: true)
                    Text(intro.body)
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                    // The name on the switch at the top, so the two connect.
                    Text(intro.name)
                        .font(.caption.weight(.semibold))
                        .padding(.horizontal, 8)
                        .padding(.vertical, 3)
                        .background(.tint.opacity(0.15), in: .capsule)
                        .foregroundStyle(.tint)
                }
                .multilineTextAlignment(.leading)
                Spacer(minLength: 0)
                Image(systemName: "chevron.right")
                    .font(.footnote.weight(.semibold))
                    .foregroundStyle(.tertiary)
            }
            .padding(16)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(.thinMaterial, in: .rect(cornerRadius: 16))
            .overlay {
                if intro.mode == current {
                    RoundedRectangle(cornerRadius: 16).stroke(.tint.opacity(0.5), lineWidth: 1.5)
                }
            }
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(.isButton)
        .accessibilityIdentifier("chooser.\(intro.mode.rawValue)")
    }
}
