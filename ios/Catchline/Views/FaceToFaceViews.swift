import SwiftUI
import UIKit

/// "Me: Chinese · Them: Spanish ▾" — face-to-face language bar (F2F-02).
struct FaceToFaceLanguageBar: View {
    let myLanguage: String
    let theirLanguage: String
    /// My language is the shared "Translate into" setting; locked while listening.
    let canChangeMine: Bool
    var onMine: () -> Void
    var onTheirs: () -> Void

    var body: some View {
        HStack(spacing: 8) {
            Button(action: onMine) {
                HStack(spacing: 4) {
                    Text("Me:").foregroundStyle(.secondary)
                    Text(Language(code: myLanguage).name)
                }
                .lineLimit(1)
            }
            .disabled(!canChangeMine)
            .accessibilityLabel(Text("My language: \(Language(code: myLanguage).name)"))
            Image(systemName: "arrow.left.arrow.right").font(.caption.weight(.bold)).foregroundStyle(.secondary)
            Button(action: onTheirs) {
                HStack(spacing: 4) {
                    Text("Them:").foregroundStyle(.secondary)
                    Text(theirLanguage == Language.auto ? String(localized: "Auto") : Language(code: theirLanguage).name)
                    Image(systemName: "chevron.down").font(.caption2.weight(.bold)).foregroundStyle(.secondary)
                }
                .lineLimit(1)
                .padding(.horizontal, 10)
                .padding(.vertical, 4)
                .background(.thinMaterial, in: .capsule)
            }
            .accessibilityLabel(Text("Their language: \(theirLanguage == Language.auto ? String(localized: "Auto") : Language(code: theirLanguage).name)"))
            Spacer()
        }
        .font(.subheadline.weight(.medium))
        .buttonStyle(.borderless)
        .padding(.horizontal, 16)
        .padding(.bottom, 8)
    }
}

/// Picker for the other person's language: Auto, recent, likely, all.
struct TheirLanguageSheet: View {
    let selection: String
    let myLanguage: String
    let recent: String
    var onPick: (String) -> Void
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            LanguagePicker(
                title: "Their language",
                selection: Binding(get: { selection }, set: { onPick($0) }),
                allowsAuto: true,
                suggested: RecentLanguages.quickChoices(recent: recent, myLanguage: myLanguage),
                excluded: [myLanguage]
            )
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
            }
        }
    }
}

/// After the user spoke before the other person's language was known:
/// "Which language should I say it in?" (F2F-02).
struct QuickLanguagePicker: View {
    let original: String
    let myLanguage: String
    let recent: String
    var onPick: (String) -> Void
    var onCancel: () -> Void
    @State private var showAll = false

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
                    ForEach(RecentLanguages.quickChoices(recent: recent, myLanguage: myLanguage).prefix(6), id: \.self) { code in
                        Button {
                            onPick(code)
                        } label: {
                            Text(Language(code: code).label)
                        }
                        .tint(.primary)
                    }
                    NavigationLink {
                        LanguagePicker(
                            title: "Their language",
                            selection: Binding(get: { "" }, set: { onPick($0) }),
                            excluded: [myLanguage]
                        )
                    } label: {
                        Text("More Languages…")
                    }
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

    @AppStorage(Prefs.theirLang) private var theirLang = Language.auto

    var body: some View {
        let state = shownState
        let label = TalkBarLabel.make(
            state,
            cancelled: cancelledAt != nil,
            theirLanguage: theirLang == Language.auto ? nil : Language(code: theirLang).inlineName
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
                onUp: touchUp
            )
        }
        .frame(maxWidth: .infinity)
        .frame(height: Self.height)
        .scaleEffect(pad.look == .pressed ? 0.97 : 1)
        .onAppear { haptics.prepare() }
        .accessibilityElement()
        .accessibilityLabel(Text(verbatim: label.subtitle.map { "\(label.title), \($0)" } ?? label.title))
        .accessibilityHint(Text("Hold the bar while you speak. When you let go, it’s read aloud to them in their language."))
        .accessibilityAddTraits(.isButton)
    }

    /// The finger decides the look while it's down; the model after that.
    private var shownState: FaceToFace.TalkState {
        switch pad.look {
        case .pressed: return .holding
        case .cancelArmed: return .cancelArmed
        case .idle:
            if faceToFace.talk == .holding || faceToFace.talk == .cancelArmed { return .idle }
            return faceToFace.talk
        }
    }

    private func touchDown() {
        haptics.play(pad.touchDown())
        cancelledAt = nil
        faceToFace.press()
    }

    private func touchMoved(_ inside: Bool) {
        if let haptic = pad.touchMoved(inside: inside) { haptics.play(haptic) }
        faceToFace.move(inside: inside)
    }

    private func touchUp(_ inside: Bool) {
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
        faceToFace.release(inside: inside)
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
    var onDown: () -> Void
    var onMove: (Bool) -> Void
    var onUp: (Bool) -> Void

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
    }

    final class TouchView: UIView {
        var onDown: () -> Void = {}
        var onMove: (Bool) -> Void = { _ in }
        var onUp: (Bool) -> Void = { _ in }
        private var tracking: UITouch?

        override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
            guard tracking == nil, let touch = touches.first else { return }
            tracking = touch
            onDown()
        }

        override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
            guard let tracking, touches.contains(tracking) else { return }
            onMove(isInside(tracking))
        }

        override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) {
            guard let tracking, touches.contains(tracking) else { return }
            self.tracking = nil
            onUp(isInside(tracking))
        }

        override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) {
            guard let tracking, touches.contains(tracking) else { return }
            self.tracking = nil
            onUp(false) // the system took the touch: treat as cancel
        }

        /// A little slack so a thumb wobble doesn't cancel.
        private func isInside(_ touch: UITouch) -> Bool {
            bounds.insetBy(dx: -24, dy: -24).contains(touch.location(in: self))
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

/// "Too noisy to hear? Tap here to show this sentence full screen." An inline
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
                    Text("Tap here to show this sentence full screen.")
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
    }
}

/// First time in face to face: how it works, once (F2F-01).
struct FaceToFaceHint: View {
    var onDismiss: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Label("Face to Face", systemImage: "person.2.wave.2.fill")
                .font(.headline)
            Text("Hold the bar while you speak. When you let go, it’s read aloud to them in their language.")
                .font(.subheadline)
            Text("They just talk — their words appear here in your language.")
                .font(.subheadline)
                .foregroundStyle(.secondary)
            Button("Got It", action: onDismiss)
                .buttonStyle(.borderedProminent)
                .controlSize(.small)
                .font(.subheadline.weight(.semibold))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(14)
        .background(.thinMaterial, in: .rect(cornerRadius: 12))
        .padding(.horizontal, 16)
        .padding(.bottom, 8)
    }
}
