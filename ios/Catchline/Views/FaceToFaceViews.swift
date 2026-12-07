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
struct TalkBar: View {
    @Environment(FaceToFace.self) private var faceToFace
    @State private var pressed = false
    @State private var size: CGSize = .zero
    private let impact = UIImpactFeedbackGenerator(style: .medium)
    private let tick = UISelectionFeedbackGenerator()

    var body: some View {
        let state = faceToFace.talk
        ZStack {
            RoundedRectangle(cornerRadius: 22, style: .continuous)
                .fill(fill(state))
            HStack(spacing: 10) {
                if state == .preparing {
                    ProgressView().tint(.white)
                } else {
                    Image(systemName: icon(state))
                        .font(.title2.weight(.semibold))
                        .symbolEffect(.variableColor.iterative, isActive: state == .holding || state == .speaking)
                }
                Text(label(state))
                    .font(.headline)
            }
            .foregroundStyle(.white)
            .padding(.horizontal, 12)
        }
        .frame(maxWidth: .infinity, minHeight: 84)
        .scaleEffect(pressed ? 0.98 : 1)
        .animation(.easeOut(duration: 0.12), value: state)
        .onGeometryChange(for: CGSize.self) { $0.size } action: { size = $0 }
        .contentShape(.rect)
        .gesture(
            DragGesture(minimumDistance: 0, coordinateSpace: .local)
                .onChanged { value in
                    if !pressed {
                        pressed = true
                        impact.impactOccurred()
                        faceToFace.press()
                    }
                    if faceToFace.move(inside: inside(value.location)) { tick.selectionChanged() }
                }
                .onEnded { value in
                    pressed = false
                    let wasInside = inside(value.location)
                    faceToFace.release(inside: wasInside)
                    if !wasInside { tick.selectionChanged() }
                }
        )
        .accessibilityElement()
        .accessibilityLabel(Text("Hold to talk"))
        .accessibilityHint(Text("Hold, speak, then let go to read it aloud in their language."))
        .accessibilityAddTraits(.isButton)
    }

    private func inside(_ point: CGPoint) -> Bool {
        // A little slack so a thumb wobble doesn't cancel.
        CGRect(origin: .zero, size: size).insetBy(dx: -24, dy: -24).contains(point)
    }

    private func fill(_ state: FaceToFace.TalkState) -> Color {
        switch state {
        case .idle: .accentColor
        case .holding: .red
        case .cancelArmed: .gray
        case .preparing, .speaking: .orange
        }
    }

    private func icon(_ state: FaceToFace.TalkState) -> String {
        switch state {
        case .idle, .holding: "mic.fill"
        case .cancelArmed: "xmark"
        case .preparing, .speaking: "speaker.wave.2.fill"
        }
    }

    private func label(_ state: FaceToFace.TalkState) -> LocalizedStringKey {
        switch state {
        case .idle: "Hold to Talk"
        case .holding: "Listening… Release to Speak"
        case .cancelArmed: "Release to Cancel"
        case .preparing: "Preparing…"
        case .speaking: "Speaking…"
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
            Button {
                faceToFace.replay(sentence)
            } label: {
                Label("Play Again", systemImage: faceToFace.playingID == sentence.id ? "speaker.wave.3.fill" : "speaker.wave.2.fill")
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
        } header: {
            Text(verbatim: "Face to Face (Debug)")
        }
    }
}
#endif

/// First time in face to face: how it works, once (F2F-01).
struct FaceToFaceHint: View {
    var onDismiss: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Label("Face to Face", systemImage: "person.2.wave.2.fill")
                .font(.headline)
            Text("Hold the bar below and speak. When you let go, it’s read aloud in their language.")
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
