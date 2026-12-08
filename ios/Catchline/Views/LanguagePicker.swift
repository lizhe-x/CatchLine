import SwiftUI

/// Searchable list of every Soniox language, suggestions first.
struct LanguagePicker: View {
    let title: LocalizedStringKey
    @Binding var selection: String
    /// Offer "Auto-detect" at the top (listening language only).
    var allowsAuto = false
    var suggested: [String] = []
    /// Languages not to offer (face to face: their language can't be mine).
    var excluded: Set<String> = []
    @State private var query = ""
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        List {
            if query.isEmpty {
                if allowsAuto {
                    Section {
                        row(Language.auto, label: Text("Auto-detect"))
                    }
                }
                if !suggested.isEmpty {
                    Section("Suggested") {
                        ForEach(suggested.filter { !excluded.contains($0) }, id: \.self) { code in
                            row(code, label: Text(Language(code: code).label))
                        }
                    }
                }
            }
            Section {
                ForEach(matches) { language in
                    row(language.code, label: Text(language.label))
                }
            } header: {
                if query.isEmpty { Text("All Languages") }
            }
        }
        .searchable(text: $query, placement: .navigationBarDrawer(displayMode: .always))
        .navigationTitle(title)
        .navigationBarTitleDisplayMode(.inline)
    }

    private var matches: [Language] {
        let all = Language.all.filter { !excluded.contains($0.code) }
        guard !query.isEmpty else { return all }
        return all.filter { $0.label.localizedStandardContains(query) || $0.code.hasPrefix(query.lowercased()) }
    }

    private func row(_ code: String, label: Text) -> some View {
        Button {
            selection = code
            dismiss()
        } label: {
            HStack {
                label
                Spacer()
                if selection == code {
                    Image(systemName: "checkmark").foregroundStyle(Color.accentColor).fontWeight(.semibold)
                }
            }
        }
        .tint(.primary)
    }
}

/// The two language sections, always from the user's point of view: "Their
/// language" (the other side) first, "Your language" second. One sheet for
/// both modes and the first-launch screen; face to face only adds a footnote.
struct LanguageSections: View {
    @Binding var sourceLang: String
    @Binding var targetLang: String
    var mode: CaptionMode = .captions
    /// Face to face while listening: my language is fixed for the session.
    var lockMine = false
    @AppStorage(Prefs.recentTheirLangs) private var recent = ""

    var body: some View {
        Section {
            TheirLanguageRows(selection: theirPick, myLanguage: targetLang, recent: recent, allowsAuto: true)
        } header: {
            Text("Their language")
        } footer: {
            switch (mode, sourceLang == targetLang) {
            case (.faceToFace, true):
                Text("Face to Face needs two different languages. While they’re the same, CatchLine finds out theirs automatically.")
            case (.faceToFace, false):
                EmptyView()
            case (.captions, true):
                Text("Same language: captions only, no translation.")
            case (.captions, false):
                Text("Optional. Picking the language you’ll hear makes captions more accurate. Auto-detect works for any language, even mixed.")
            }
        }
        Section {
            NavigationLink {
                LanguagePicker(title: "Your language", selection: $targetLang, suggested: targetSuggestions)
            } label: {
                Text(Language(code: targetLang).label)
            }
            .disabled(lockMine)
        } header: {
            Text("Your language")
        } footer: {
            if mode == .faceToFace {
                Text("In Face to Face, what you say is also translated into their language and read aloud.")
            }
        }
    }

    /// A pick by hand: the setting for both modes, and first in the short list next time.
    private var theirPick: Binding<String> {
        Binding(get: { sourceLang }, set: { code in
            sourceLang = code
            RecentLanguages.remember(code)
        })
    }

    private var targetSuggestions: [String] {
        var seen = Set<String>()
        return ([Language.systemTarget] + Locale.preferredLanguages.compactMap(Language.sonioxCode(for:)))
            .filter { seen.insert($0).inserted }
    }

}

/// The "their language" choices, one component and one order everywhere
/// (both modes' sheet, first launch, the quick picker): Auto (optional),
/// recent picks, the usual guesses, the current pick, then every language.
struct TheirLanguageRows: View {
    @Binding var selection: String
    let myLanguage: String
    let recent: String
    var allowsAuto = true

    var body: some View {
        if allowsAuto {
            row(Language.auto, Text("Auto-detect"))
        }
        ForEach(RecentLanguages.shortList(recent: recent, myLanguage: myLanguage, current: selection), id: \.self) { code in
            row(code, Text(Language(code: code).label))
        }
        NavigationLink {
            // The quick picker (no Auto) must name a language other than mine;
            // the sheet allows mine (caption mode: captions only).
            LanguagePicker(title: "Their language", selection: $selection, allowsAuto: allowsAuto,
                           suggested: RecentLanguages.quickChoices(recent: recent, myLanguage: myLanguage),
                           excluded: allowsAuto ? [] : [myLanguage])
        } label: {
            Text("More Languages…")
        }
    }

    private func row(_ code: String, _ label: Text) -> some View {
        Button {
            selection = code
        } label: {
            HStack {
                label
                Spacer()
                if selection == code {
                    Image(systemName: "checkmark").foregroundStyle(Color.accentColor).fontWeight(.semibold)
                }
            }
        }
        .tint(.primary)
    }
}

/// The header's language pair, the same in both modes, always from the
/// user's point of view: their language on the LEFT, mine on the RIGHT.
/// Caption mode: a one-way arrow (their speech → my captions). Face to face:
/// a two-way arrow, part of the label (not a button). Tapping opens the sheet.
struct LanguagePairBar: View {
    let mode: CaptionMode
    let theirs: String
    let mine: String
    var captionsOnly = false
    /// Caption mode with a specific language: swap their/my language.
    var onSwap: (() -> Void)?
    var onOpen: () -> Void

    var body: some View {
        HStack(spacing: 8) {
            Button(action: onOpen) {
                HStack(spacing: 6) {
                    Image(systemName: "globe")
                    Text(theirs)
                    Image(systemName: LanguagePairBar.arrow(mode))
                        .font(.caption.weight(.bold))
                        .foregroundStyle(.secondary)
                        .accessibilityHidden(true)
                    Text(mine)
                    if captionsOnly {
                        Text("Captions only").foregroundStyle(.secondary)
                    }
                    Image(systemName: "chevron.down").font(.caption2.weight(.bold)).foregroundStyle(.secondary)
                }
                .lineLimit(1)
            }
            .accessibilityLabel(Text("Languages"))
            .accessibilityIdentifier("languages")
            .accessibilityValue(Text(verbatim: "\(theirs), \(mine)"))
            Spacer()
            if let onSwap {
                Button(action: onSwap) {
                    Image(systemName: "arrow.left.arrow.right")
                }
                .accessibilityLabel("Swap languages")
            }
        }
        .font(.subheadline.weight(.medium))
        .buttonStyle(.borderless)
        .padding(.horizontal, 16)
        .padding(.bottom, 8)
    }

    static func arrow(_ mode: CaptionMode) -> String {
        mode == .faceToFace ? "arrow.left.and.right" : "arrow.right"
    }
}

/// First launch: pick languages before anything else.
struct OnboardingView: View {
    @AppStorage(Prefs.sourceLang) private var sourceLang = Language.auto
    @AppStorage(Prefs.targetLang) private var targetLang = Language.systemTarget
    @AppStorage(Prefs.onboarded) private var onboarded = false

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    VStack(spacing: 10) {
                        Image(systemName: "captions.bubble.fill")
                            .font(.system(size: 44))
                            .foregroundStyle(.tint)
                        Text("Choose Your Languages")
                            .font(.title2.bold())
                        Text("CatchLine listens and shows live captions, translated into your language.")
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                            .multilineTextAlignment(.center)
                    }
                    .frame(maxWidth: .infinity)
                    .listRowBackground(Color.clear)
                }
                LanguageSections(sourceLang: $sourceLang, targetLang: $targetLang)
            }
            .safeAreaInset(edge: .bottom) {
                Button {
                    // Persist the defaults too, so they don't shift with the system language later.
                    UserDefaults.standard.set(sourceLang, forKey: Prefs.sourceLang)
                    UserDefaults.standard.set(targetLang, forKey: Prefs.targetLang)
                    onboarded = true
                } label: {
                    Text("Continue").font(.headline).frame(maxWidth: .infinity, minHeight: 50)
                }
                .accessibilityIdentifier("onboarding.continue")
                .buttonStyle(.borderedProminent)
                .padding(.horizontal, 16)
                .padding(.bottom, 8)
                .background(.bar)
            }
        }
    }
}

/// Language sheet opened from the caption screen's language bar.
struct LanguageSheet: View {
    @Binding var sourceLang: String
    @Binding var targetLang: String
    var mode: CaptionMode = .captions
    var lockMine = false
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                LanguageSections(sourceLang: $sourceLang, targetLang: $targetLang, mode: mode, lockMine: lockMine)
            }
            .navigationTitle("Languages")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
        }
    }
}
