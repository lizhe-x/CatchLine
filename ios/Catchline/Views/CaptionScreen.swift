import SwiftUI

struct CaptionScreen: View {
    @Environment(Captioner.self) private var captioner
    @AppStorage(Prefs.sourceLang) private var sourceLang = Language.auto
    @AppStorage(Prefs.targetLang) private var targetLang = Language.systemTarget
    @AppStorage(Prefs.onboarded) private var onboarded = false
    @AppStorage(Prefs.sourceTipAnswered) private var sourceTipAnswered = false
    @AppStorage(Prefs.fontScale) private var fontScale = 1.0
    @AppStorage(Prefs.terms) private var terms = ""
    @AppStorage(Prefs.background) private var background = ""
    @AppStorage(Prefs.crossBorderConsent) private var crossBorderConsent = false
    @AppStorage(Prefs.captionMode) private var mode = CaptionMode.captions
    @AppStorage(Prefs.recentTheirLangs) private var recentTheirLangs = ""
    @AppStorage(Prefs.modeChooserShown) private var modeChooserShown = false
    @State private var showModeChooser = false
    @Environment(FaceToFace.self) private var faceToFace
    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase
    @State private var showSettings = false
    @State private var showPaywall = false
    @State private var confirmNewSession = false
    @State private var showLanguages = false
    @State private var askCrossBorderConsent = false
    /// Detected language offered as the listening language after an auto-detect session.
    @State private var suggestedSource: String?

    var body: some View {
        VStack(spacing: 0) {
            modePicker
            header
            languageBar
            AllowanceBar { showPaywall = true }
            Divider()
            CaptionList(transcript: captioner.transcript, fontScale: fontScale, waiting: captioner.status == .live, mode: mode,
                        listening: captioner.isRunning)
            if mode == .faceToFace, let notice = faceToFace.notice {
                Text(notice)
                    .accessibilityIdentifier("notice")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(12)
                    .background(.thinMaterial, in: .rect(cornerRadius: 10))
                    .padding(.horizontal, 16)
                    .padding(.bottom, 8)
                    .onTapGesture { faceToFace.notice = nil }
            }
            if let message = captioner.message {
                Text(message)
                    .accessibilityIdentifier("message")
                    .font(.footnote)
                    .foregroundStyle(captioner.status == .error ? .red : .secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(12)
                    .background(.thinMaterial, in: .rect(cornerRadius: 10))
                    .padding(.horizontal, 16)
                    .padding(.bottom, 8)
            }
            if let code = suggestedSource { sourceTip(code) }
            Divider()
            controls
        }
        .task {
            // The talk bar starts face to face itself; it must ask for the
            // cross-border consent first where needed (after the touch).
            let china = await AppConfig.isMainlandChinaStorefront()
            faceToFace.consentRequired = { china && !UserDefaults.standard.bool(forKey: Prefs.crossBorderConsent) }
            let ask = $askCrossBorderConsent
            faceToFace.onConsentNeeded = { ask.wrappedValue = true }
            #if DEBUG
            SelfTest.mark("screen.appear", ["mode": mode.rawValue, "onboarded": onboarded])
            #endif
            if AppConfig.autoStart && captioner.status == .idle { start() }
            if AppConfig.showSettings { showSettings = true }
            if AppConfig.showPaywall { showPaywall = true }
            offerModeChooser()
            // Opened in face to face: the voice, once the launch is over.
            try? await Task.sleep(for: .seconds(1))
            if mode == .faceToFace { faceToFace.warmUpVoice() }
        }
        .onChange(of: scenePhase) { _, phase in
            // Voices don't stay loaded in the background (SystemSpeechEngine).
            if phase == .active, mode == .faceToFace { faceToFace.warmUpVoice() }
        }
        .sheet(isPresented: $showModeChooser) {
            ModeChooserCard(current: mode) { chosen in
                mode = chosen // not listening (the card never shows while listening)
                showModeChooser = false
            }
        }
        .onChange(of: showModeChooser) { _, showing in
            faceToFace.chooserVisible = showing
        }
        #if DEBUG
        .modifier(SelfTestScreenProbe(sheets: [
            "modeChooser": showModeChooser, "settings": showSettings, "paywall": showPaywall,
            "languages": showLanguages, "consent": askCrossBorderConsent, "onboarding": !onboarded,
            "quickPicker": faceToFace.pendingPick != nil, "fullScreen": faceToFace.fullScreen != nil,
        ], status: "\(captioner.status)", mode: mode.rawValue))
        #endif
        // Wait for the first-launch screen, the paywall and the consent alert.
        .onChange(of: onboarded) { offerModeChooser() }
        .onChange(of: showPaywall) { offerModeChooser() }
        .onChange(of: askCrossBorderConsent) { offerModeChooser() }
        .onChange(of: showSettings) { offerModeChooser() }
        .onChange(of: showLanguages) { offerModeChooser() }
        .sheet(isPresented: $showSettings) {
            SettingsSheet(showPaywall: $showPaywall)
        }
        .sheet(isPresented: $showPaywall) {
            PaywallSheet()
        }
        .sheet(isPresented: $showLanguages) {
            // One sheet for both modes; face to face adds a footnote and keeps
            // my language fixed while listening.
            LanguageSheet(sourceLang: $sourceLang, targetLang: $targetLang, mode: mode,
                          lockMine: mode == .faceToFace && captioner.isRunning)
        }
        .onChange(of: sourceLang) {
            if mode == .faceToFace { faceToFace.theirLanguageSettingChanged(settings: settings) }
        }
        .onChange(of: targetLang) {
            if mode == .faceToFace { faceToFace.theirLanguageSettingChanged(settings: settings) }
        }
        .sheet(item: Binding(get: { faceToFace.pendingPick }, set: { if $0 == nil { faceToFace.dismissPick() } })) { pick in
            QuickLanguagePicker(original: pick.original, myLanguage: targetLang, recent: recentTheirLangs) { code in
                faceToFace.pick(code)
            } onCancel: {
                faceToFace.dismissPick()
            }
        }
        .fullScreenCover(item: Binding(get: { faceToFace.fullScreen }, set: { if $0 == nil { faceToFace.closeFullScreen() } })) { sentence in
            FullScreenSentence(sentence: sentence)
        }
        .onChange(of: mode) { _, newMode in
            // The modes are separate sessions: switching stops listening.
            Task { await faceToFace.switchMode(to: newMode) }
        }
        .fullScreenCover(isPresented: Binding(get: { !onboarded }, set: { onboarded = !$0 })) {
            OnboardingView()
        }
        .onChange(of: captioner.status) { old, status in
            if status == .quotaExhausted { showPaywall = true }
            if status.isActive { suggestedSource = nil }
            if !status.isActive { faceToFace.resetSession() }
            if old == .stopping, !status.isActive { offerDetectedSource() }
            if !status.isActive { offerModeChooser() }
        }
        .confirmationDialog("Starting a new session clears the current captions", isPresented: $confirmNewSession, titleVisibility: .visible) {
            Button("Clear and Start", role: .destructive) { start() }
        } message: {
            Text("You can export them first.")
        }
        .alert("Audio Is Processed in the United States", isPresented: $askCrossBorderConsent) {
            Button("Agree and Start") {
                crossBorderConsent = true
                start()
            }
            // This alert only exists on the China mainland App Store.
            Button("Privacy Policy") { openURL(AppConfig.legalPages(china: true).privacy) }
            Button("Not Now", role: .cancel) {}
        } message: {
            Text("To show captions and translations, CatchLine sends your microphone audio, and any keywords or background you enter, over an encrypted connection to Soniox Inc. in the United States for speech recognition and translation. Soniox doesn’t keep the audio or text after returning results. Your usage time and subscription status are stored on Amazon Web Services servers in the United States. You can withdraw this consent at any time in Settings.")
        }
    }

    /// "Captions | Face to Face" (F2F-01): one tap, remembered.
    private var modePicker: some View {
        Picker("Mode", selection: $mode) {
            Text("Captions").tag(CaptionMode.captions)
            Text("Face to Face").tag(CaptionMode.faceToFace)
        }
        .pickerStyle(.segmented)
        .accessibilityIdentifier("modePicker")
        .disabled(captioner.status == .stopping)
        .padding(.horizontal, 16)
        .padding(.top, 8)
    }

    private var settings: CaptionSettings {
        CaptionSettings(sourceLang: sourceLang, targetLang: targetLang, terms: terms, background: background)
    }

    private var header: some View {
        HStack(spacing: 10) {
            Circle()
                .fill(statusColor)
                .frame(width: 8, height: 8)
                .phaseAnimator([1.0, 0.35]) { dot, phase in
                    dot.opacity(captioner.status == .live ? phase : 1)
                } animation: { _ in .easeInOut(duration: 0.8) }
            Text(captioner.status.label).font(.subheadline).foregroundStyle(.secondary)
                .accessibilityIdentifier("status")
            if let startedAt = captioner.startedAt {
                TimelineView(.periodic(from: .now, by: 1)) { context in
                    Text(formatElapsed((captioner.endedAt ?? context.date).timeIntervalSince(startedAt)))
                        .font(.subheadline.monospacedDigit())
                }
            }
            Spacer()
            Button("A−") { fontScale = max(0.8, ((fontScale - 0.1) * 10).rounded() / 10) }
                .accessibilityLabel("Smaller text")
            Button("A+") { fontScale = min(2.2, ((fontScale + 0.1) * 10).rounded() / 10) }
                .accessibilityLabel("Larger text")
            Button {
                showSettings = true
            } label: {
                Image(systemName: "slider.horizontal.3")
            }
            .disabled(captioner.status.isActive)
            .accessibilityLabel("Settings")
            .accessibilityIdentifier("settings")
        }
        .font(.body.weight(.semibold))
        .buttonStyle(.borderless)
        .padding(.horizontal, 16)
        .padding(.vertical, 10)
    }

    /// "Spanish → 中文" (captions) / "Auto · Spanish ↔ 中文" (face to face):
    /// their language left, mine right, in both modes; tap to change.
    private var languageBar: some View {
        let display = LanguagePairDisplay.make(
            mode: mode, picked: sourceLang, mine: targetLang,
            faceToFaceTheirs: faceToFace.theirLanguageLabel
        )
        return LanguagePairBar(
            mode: mode,
            theirs: display.theirs,
            mine: display.mine,
            captionsOnly: display.captionsOnly,
            onSwap: display.canSwap ? { (sourceLang, targetLang) = (targetLang, sourceLang) } : nil,
            onOpen: { showLanguages = true }
        )
        // Caption mode: fixed while listening (as before). Face to face: their
        // language can change mid-conversation; the sheet locks mine.
        .disabled(captioner.status == .stopping || (mode == .captions && captioner.status.isActive))
    }

    /// The one-time "what do you want to do?" card, when nothing else is up.
    private func offerModeChooser() {
        let moment = ModeChooserRule.Moment(
            onboarded: onboarded,
            alreadyShown: modeChooserShown,
            listening: captioner.status.isActive || captioner.status == .stopping,
            paywall: showPaywall,
            consentAlert: askCrossBorderConsent,
            otherSheet: showSettings || showLanguages || faceToFace.pendingPick != nil || faceToFace.fullScreen != nil || showModeChooser,
            tipVisible: faceToFace.tipRowID != nil
        )
        guard ModeChooserRule.shouldShow(moment) else { return }
        Task {
            // Let a closing sheet / the first-launch screen finish first.
            try? await Task.sleep(for: .milliseconds(600))
            guard !modeChooserShown, !showPaywall, !askCrossBorderConsent, !captioner.status.isActive else { return }
            modeChooserShown = true // once per install, even if the app is closed with it open
            showModeChooser = true
        }
    }

    private func offerDetectedSource() {
        guard sourceLang == Language.auto, !sourceTipAnswered,
              let code = captioner.transcript.dominantSpokenLanguage(), code != targetLang,
              Language.sonioxCodes.contains(code) else { return }
        withAnimation { suggestedSource = code }
    }

    private func sourceTip(_ code: String) -> some View {
        let name = Language(code: code).name
        return VStack(alignment: .leading, spacing: 10) {
            Text("Most of what you heard was \(name). Set it as their language for more accurate captions?")
                .font(.footnote)
            HStack {
                Button("Use \(name)") {
                    sourceLang = code
                    sourceTipAnswered = true
                    withAnimation { suggestedSource = nil }
                }
                .buttonStyle(.borderedProminent)
                Button("Not Now") {
                    sourceTipAnswered = true
                    withAnimation { suggestedSource = nil }
                }
                .buttonStyle(.bordered)
            }
            .controlSize(.small)
            .font(.footnote.weight(.semibold))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(.thinMaterial, in: .rect(cornerRadius: 10))
        .padding(.horizontal, 16)
        .padding(.bottom, 8)
    }

    @ViewBuilder
    private var controls: some View {
        HStack(spacing: 12) {
            if mode == .faceToFace {
                // Face to face has no separate Start: the bar is always here and
                // starts listening itself (hold = speak, tap = just listen).
                TalkBar()
                if captioner.isRunning || captioner.status == .stopping {
                    Button(role: .destructive) {
                        Task { await captioner.stop() }
                    } label: {
                        // The bordered style adds ~7 pt above and below: match the bar.
                        Image(systemName: "stop.fill").frame(width: 30, height: TalkBar.height - 14)
                    }
                    .buttonStyle(.bordered)
                    .tint(.red)
                    .disabled(captioner.status == .stopping)
                    .accessibilityLabel("Stop")
                    .accessibilityIdentifier("stop")
                } else if !captioner.transcript.isEmpty, let file = exportFile() {
                    ShareLink(item: file) {
                        Image(systemName: "square.and.arrow.up").frame(width: 30, height: TalkBar.height - 14)
                    }
                    .buttonStyle(.bordered)
                    .accessibilityLabel("Export")
                    .accessibilityIdentifier("export")
                }
            } else if captioner.status.isActive || captioner.status == .stopping {
                Button(role: .destructive) {
                    Task { await captioner.stop() }
                } label: {
                    Text("Stop").frame(maxWidth: .infinity, minHeight: 50)
                }
                .buttonStyle(.borderedProminent)
                .tint(.red)
                .disabled(captioner.status == .stopping)
                .accessibilityIdentifier("stop")
            } else {
                Button {
                    #if DEBUG
                    SelfTest.mark("captions.start_tap")
                    #endif
                    if captioner.transcript.isEmpty { start() } else { confirmNewSession = true }
                } label: {
                    Text(captioner.transcript.isEmpty ? "Start" as LocalizedStringKey : "New Session").frame(maxWidth: .infinity, minHeight: 50)
                }
                .buttonStyle(.borderedProminent)
                .accessibilityIdentifier("start")
                if captioner.status == .quotaExhausted {
                    Button {
                        showPaywall = true
                    } label: {
                        Text("Upgrade").frame(minHeight: 50)
                    }
                    .buttonStyle(.bordered)
                }
                if !captioner.transcript.isEmpty, let file = exportFile() {
                    ShareLink(item: file) {
                        Label("Export", systemImage: "square.and.arrow.up").frame(minHeight: 50)
                    }
                    .buttonStyle(.bordered)
                    .accessibilityIdentifier("export")
                }
            }
        }
        .font(.headline)
        .padding(.horizontal, 16)
        .padding(.vertical, 12)
    }

    private var statusColor: Color {
        switch captioner.status {
        case .live, .waiting: .green
        case .starting, .reconnecting, .interrupted, .stopping: .orange
        case .error, .quotaExhausted: .red
        case .idle: .gray
        }
    }

    private func start() {
        let settings = settings
        let mode = mode
        Task {
            if !crossBorderConsent, await AppConfig.isMainlandChinaStorefront() {
                askCrossBorderConsent = true
                return
            }
            if mode == .faceToFace {
                await faceToFace.start(settings: settings)
            } else {
                await captioner.start(with: settings)
            }
        }
    }

    private func exportFile() -> URL? {
        guard let startedAt = captioner.startedAt else { return nil }
        let text = captioner.transcript.exportText(startedAt: startedAt, sourceLang: sourceLang, targetLang: targetLang)
        let stamp = startedAt.formatted(.verbatim("\(year: .defaultDigits)\(month: .twoDigits)\(day: .twoDigits)-\(hour: .twoDigits(clock: .twentyFourHour, hourCycle: .zeroBased))\(minute: .twoDigits)", timeZone: .current, calendar: .current))
        let url = FileManager.default.temporaryDirectory.appending(path: "catchline-\(stamp).txt")
        do {
            try text.write(to: url, atomically: true, encoding: .utf8)
            return url
        } catch {
            return nil
        }
    }
}

/// "今日 2:40" / "试用 2:58:10" / "本月 39.5h" — counts down live while streaming.
/// "Left today: 2m 30s  [Upgrade to Pro]" — counts down live while streaming.
private struct AllowanceBar: View {
    @Environment(Captioner.self) private var captioner
    var onUpgrade: () -> Void

    var body: some View {
        if let plan = captioner.plan {
            TimelineView(.periodic(from: .now, by: 1)) { context in
                let left = captioner.remainingSeconds(at: context.date) ?? plan.remainingSeconds
                HStack(spacing: 8) {
                    Group {
                        Image(systemName: "clock")
                        Text(label(plan.kind, left)).monospacedDigit()
                    }
                    // Not on the whole row: the button's white text would turn grey too.
                    .foregroundStyle(left < 60 ? .orange : .secondary)
                    Spacer()
                    if plan.kind == .free {
                        Button("Upgrade to Pro", action: onUpgrade)
                            .font(.footnote.weight(.semibold))
                            .buttonStyle(.borderedProminent)
                            .buttonBorderShape(.capsule)
                            .controlSize(.small)
                    }
                }
                .font(.footnote)
                .padding(.horizontal, 16)
                .padding(.bottom, 8)
            }
        }
    }

    private func label(_ kind: PlanStatus.Kind, _ seconds: Int) -> String {
        let duration = Duration.seconds(seconds)
        switch kind {
        case .free:
            let text = duration.formatted(.units(allowed: [.minutes, .seconds], width: .abbreviated, zeroValueUnits: .show(length: 1)))
            return String(localized: "Left today: \(text)")
        case .trial:
            let text = duration.formatted(.units(allowed: [.hours, .minutes], width: .abbreviated))
            return String(localized: "Trial time left: \(text)")
        case .paid:
            let text = duration.formatted(.units(allowed: [.hours, .minutes], width: .abbreviated))
            return String(localized: "Left this month: \(text)")
        }
    }
}

/// Newest caption on top: the in-progress (grey) line, then finished rows
/// from newest to oldest. While following, the list stays pinned to the top;
/// scrolling down into older lines stops following until the user scrolls
/// back up or taps "Jump to Latest". Export order is unaffected (it reads
/// `transcript.rows`, which stays chronological).
private struct CaptionList: View {
    let transcript: Transcript
    let fontScale: Double
    let waiting: Bool
    var mode: CaptionMode = .captions
    var listening = false
    @Environment(FaceToFace.self) private var faceToFace
    @State private var stickToTop = true
    @State private var atTop = true

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 0) {
                    Color.clear.frame(height: 1).id("top")
                    if transcript.rows.isEmpty && transcript.liveSource.isEmpty {
                        // What this mode is for, then how to start (until captions exist).
                        ModeEmptyState(intro: .of(mode), howTo: ModeIntro.howToStart(mode, listening: listening))
                            .frame(maxWidth: .infinity)
                            .padding(.top, 72)
                    }
                    // Live text that will start a row of its own shows apart, on top;
                    // otherwise it grows the newest row (where it will end up).
                    let hasLive = !transcript.liveSource.isEmpty || !transcript.liveTarget.isEmpty
                    let liveApart = hasLive && transcript.liveStartsNewRow
                    if liveApart {
                        CaptionRowView(source: "", target: "", liveSource: transcript.liveSource, liveTarget: transcript.liveTarget,
                                       fontScale: fontScale, mode: mode, translated: transcript.liveTranslated, awaiting: listening)
                        Divider()
                    }
                    let awaiting = listening ? transcript.rowsAwaitingTranslation : []
                    ForEach(transcript.rows.reversed()) { row in
                        let isLast = row.id == transcript.rows.last?.id
                        let liveHere = isLast && hasLive && !liveApart
                        let sentence = mode == .faceToFace ? faceToFace.sentence(for: row) : nil
                        CaptionRowView(
                            source: row.source,
                            target: row.target,
                            liveSource: liveHere ? transcript.liveSource : "",
                            liveTarget: liveHere ? transcript.liveTarget : "",
                            fontScale: fontScale,
                            mode: mode,
                            translated: row.expectsTranslation || (liveHere && row.segments.isEmpty && transcript.liveTranslated),
                            awaiting: awaiting.contains(row.id),
                            sentence: sentence,
                            isPlaying: sentence != nil && faceToFace.playingID == sentence?.id,
                            onReplay: { sentence.map(faceToFace.toggle) },
                            onFullScreen: { faceToFace.showFullScreen(sentence) },
                            showsTip: faceToFace.tipRowID == row.id,
                            onDismissTip: { faceToFace.dismissTip() }
                        )
                        Divider()
                    }
                }
                .padding(.horizontal, 20)
            }
            // New captions grow the content at the top. While following, keep
            // the top in view; while the user reads older lines, keep the
            // bottom edge still so the lines they're reading don't slide away.
            .defaultScrollAnchor(stickToTop ? .top : .bottom, for: .sizeChanges)
            .onScrollGeometryChange(for: Bool.self) { geometry in
                geometry.contentOffset.y + geometry.contentInsets.top <= 48
            } action: { _, isAtTop in
                // Only the user's own drags unstick (see onScrollPhaseChange);
                // a layout change that briefly reads as "not at top" must not.
                atTop = isAtTop
                if isAtTop { stickToTop = true }
            }
            .onScrollPhaseChange { oldPhase, newPhase in
                if newPhase == .interacting {
                    stickToTop = false
                } else if newPhase == .idle, oldPhase != .idle {
                    stickToTop = atTop
                }
            }
            .onChange(of: transcript.rows) { scrollIfSticky(proxy) }
            .onChange(of: transcript.liveSource) { scrollIfSticky(proxy) }
            .onChange(of: fontScale) { scrollIfSticky(proxy) }
            .overlay(alignment: .top) {
                if !stickToTop {
                    Button {
                        stickToTop = true
                        withAnimation { proxy.scrollTo("top", anchor: .top) }
                    } label: {
                        Label("Jump to Latest", systemImage: "arrow.up")
                            .font(.subheadline.weight(.semibold))
                            .padding(.horizontal, 16)
                            .padding(.vertical, 8)
                    }
                    .buttonStyle(.borderedProminent)
                    .clipShape(.capsule)
                    .accessibilityIdentifier("jumpToLatest")
                    .padding(.top, 12)
                }
            }
        }
    }

    private func scrollIfSticky(_ proxy: ScrollViewProxy) {
        guard stickToTop else { return }
        proxy.scrollTo("top", anchor: .top)
    }
}

private struct CaptionRowView: View {
    let source: String
    let target: String
    let liveSource: String
    let liveTarget: String
    let fontScale: Double
    var mode: CaptionMode = .captions
    /// The row's speech gets translated (big translation, small original).
    var translated = false
    /// Its translation can still arrive ("…" until it does).
    var awaiting = false
    /// Face to face, the user's own rows: replay (F2F-05) and full screen (F2F-06).
    var sentence: FaceToFace.Sentence?
    var isPlaying = false
    var onReplay: () -> Void = {}
    var onFullScreen: () -> Void = {}
    /// The one-off "Too noisy to hear?" tip, under this row's full-screen button.
    var showsTip = false
    var onDismissTip: () -> Void = {}

    var body: some View {
        // Same rule in both modes: translation big, original small (see CaptionLines).
        let lines = CaptionLines(source: source, target: target, liveSource: liveSource, liveTarget: liveTarget,
                                 translated: translated, awaiting: awaiting)
        let text = VStack(alignment: .leading, spacing: 4) {
            Group {
                // Accessibility identifiers: UI tests tell the big line from the small one.
                if lines.placeholder {
                    Text(verbatim: "…").foregroundStyle(.tertiary) // translation on its way
                        .accessibilityIdentifier("caption.placeholder")
                } else {
                    (Text(lines.big) + Text(lines.big.isEmpty ? lines.bigLive.trimmingCharacters(in: .whitespaces) : lines.bigLive).foregroundStyle(.tertiary))
                        .accessibilityIdentifier("caption.big")
                }
            }
            .font(.system(size: 22 * fontScale, weight: .medium))
            if !lines.small.isEmpty || !lines.smallLive.isEmpty {
                (Text(lines.small) + Text(lines.smallLive).foregroundStyle(.tertiary))
                    .font(.system(size: 18 * fontScale))
                    .foregroundStyle(.secondary)
                    .accessibilityIdentifier("caption.small")
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, 10 * fontScale)

        if sentence != nil {
            VStack(alignment: .trailing, spacing: 0) {
                ownRow(text)
                if showsTip {
                    FullScreenTipView(onOpen: onFullScreen, onDismiss: onDismissTip)
                        .padding(.bottom, 10)
                        .transition(.opacity.combined(with: .move(edge: .top)))
                }
            }
            .animation(.easeOut(duration: 0.2), value: showsTip)
        } else if mode == .captions {
            text.textSelection(.enabled)
        } else {
            text
        }
    }

    private func ownRow(_ text: some View) -> some View {
            HStack(alignment: .top, spacing: 8) {
                text
                    .contentShape(.rect)
                    .onTapGesture(count: 2, perform: onFullScreen)
                    .accessibilityAction(named: Text("Show Full Screen"), onFullScreen)
                // Side by side, 44 pt each: the row is no taller than one button.
                HStack(spacing: 0) {
                    Button(action: onReplay) {
                        Image(systemName: SpeakerButton.symbol(playing: isPlaying))
                            .font(.title3)
                            .frame(width: 44, height: 44)
                            .contentTransition(.symbolEffect(.replace))
                    }
                    .accessibilityLabel(isPlaying ? Text("Stop") : Text("Play Again"))
                    Button(action: onFullScreen) {
                        Image(systemName: "arrow.up.left.and.arrow.down.right")
                            .font(.body.weight(.semibold))
                            .frame(width: 44, height: 44)
                    }
                    .accessibilityLabel("Show Full Screen")
                }
                .buttonStyle(.borderless)
                .padding(.top, 4 * fontScale)
            }
    }
}

#if DEBUG
/// Self-test probe: which sheet / alert / full screen is up, the status, the mode.
private struct SelfTestScreenProbe: ViewModifier {
    let sheets: [String: Bool]
    let status: String
    let mode: String

    func body(content: Content) -> some View {
        content
            .onChange(of: sheets) { old, new in
                for (name, shown) in new where old[name] != shown {
                    SelfTest.mark("ui.sheet", ["name": name, "shown": shown])
                }
            }
            .onChange(of: status) { _, value in SelfTest.mark("status", ["value": value]) }
            .onChange(of: mode) { _, value in SelfTest.mark("mode.changed", ["to": value]) }
    }
}
#endif
