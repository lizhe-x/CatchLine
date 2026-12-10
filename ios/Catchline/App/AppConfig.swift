import Foundation
import StoreKit

/// Deployment values from `npm run deploy` (CatchlineApp stack outputs).
nonisolated enum AppConfig {
    static let apiBaseURL = URL(string: "https://catchline.deskfox.cn")!

    /// Subscription group "Catchline Pro", highest level first:
    /// 1. yearly.now — no trial, only offered once trial hours run out; as the
    ///    top level, buying it during a trial upgrades (and charges) immediately.
    /// 2. yearly, 3. monthly — both with a 7-day free trial (one per Apple ID per group).
    static let yearlyNowProductID = "com.deskfox.catchline.yearly.now"
    static let yearlyProductID = "com.deskfox.catchline.yearly"
    static let monthlyProductID = "com.deskfox.catchline.monthly"
    static var productIDs: [String] { [yearlyNowProductID, yearlyProductID, monthlyProductID] }

    static let termsURL = URL(string: "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/")!

    /// CatchLine's own legal pages.
    struct LegalPages: Equatable {
        let privacy: URL
        let fairUse: URL
    }

    /// On the product site, except for people on the China mainland App Store:
    /// the MIIT App filing names deskfox.cn as the app's site, so theirs stay
    /// there (docs/china/上线清单.md). Versions up to 2.0.2 use the old address
    /// everywhere: those pages have to stay online.
    static func legalPages(china: Bool) -> LegalPages {
        china
            ? LegalPages(privacy: URL(string: "https://catchline.deskfox.cn/privacy.html")!,
                         fairUse: URL(string: "https://catchline.deskfox.cn/fair-use.html")!)
            : LegalPages(privacy: URL(string: "https://catchlineapp.com/privacy")!,
                         fairUse: URL(string: "https://catchlineapp.com/fair-use")!)
    }

    /// MIIT App filing number, shown in Settings on the China mainland App Store.
    static let icpNumber = "京ICP备2026019375号-5A"
    static let icpURL = URL(string: "https://beian.miit.gov.cn")!

    static let sonioxWebSocketURL = URL(string: "wss://stt-rt.soniox.com/transcribe-websocket")!
    /// Current real-time model per GET https://api.soniox.com/v1/models (2026-10).
    static let sonioxModel = "stt-rt-v5"
    /// Face-to-face speech (GET https://api.soniox.com/v1/tts-models, 2026-12).
    static let sonioxTTSWebSocketURL = URL(string: "wss://tts-rt.soniox.com/tts-websocket")!
    static let sonioxTTSModel = "tts-rt-v2"
    /// Face-to-face voice. 2.0.1 ships with the system voice: the backend's
    /// `/api/tts-key` (needed for Soniox TTS) isn't deployed, and with the
    /// system voice as default the app never requests it. Switch back to
    /// `.soniox` (release → first sound ≈ 0.6 s from a Mac, more natural voice)
    /// once the endpoint is live. Debug builds can pick either in Settings.
    static let defaultSpeechEngine = SpeechEngineKind.system

    #if DEBUG
    static let isDebugBuild = true
    #else
    static let isDebugBuild = false
    #endif

    #if DEBUG
    /// Launch with `-CatchlineLocalMock YES` to use the Vite dev mock at
    /// http://localhost:5173 (simulator shares the Mac's network; the
    /// simulator also can't do App Attest, so requests go unsigned).
    static var useLocalMock: Bool { UserDefaults.standard.bool(forKey: "CatchlineLocalMock") }
    /// Launch with `-CatchlineAudioFile /path/to/file.wav` to feed a file
    /// instead of the microphone (looped, real-time pace).
    static var audioFilePath: String? { UserDefaults.standard.string(forKey: "CatchlineAudioFile") }
    /// Launch with `-CatchlineAutoStart YES` to start captioning on launch (UI-free tests).
    static var autoStart: Bool { UserDefaults.standard.bool(forKey: "CatchlineAutoStart") }
    /// Launch with `-CatchlineShowSettings YES` to open Settings (screenshots).
    static var showSettings: Bool { UserDefaults.standard.bool(forKey: "CatchlineShowSettings") }
    /// Launch with `-CatchlineShowPaywall YES` to open the paywall (screenshots).
    static var showPaywall: Bool { UserDefaults.standard.bool(forKey: "CatchlineShowPaywall") }
    /// Launch with `-CatchlineStorefront CHN` to act as if on the China mainland App Store.
    static var storefrontOverride: String? { UserDefaults.standard.string(forKey: "CatchlineStorefront") }
    #else
    static let useLocalMock = false
    static let audioFilePath: String? = nil
    static let autoStart = false
    static let showSettings = false
    static let showPaywall = false
    static let storefrontOverride: String? = nil
    #endif

    /// Users on the China mainland App Store must separately consent before
    /// audio goes abroad (PIPL art. 39): Soniox and our servers are in the US.
    static func isMainlandChinaStorefront() async -> Bool {
        if let storefrontOverride { return storefrontOverride == "CHN" }
        return await Storefront.current?.countryCode == "CHN"
    }

    static var apiBase: URL {
        useLocalMock ? localMockURL : apiBaseURL
    }

    #if DEBUG
    /// The self-test runs its own mock (`-CatchlineMockURL http://localhost:5180`).
    static var localMockURL: URL {
        UserDefaults.standard.string(forKey: "CatchlineMockURL").flatMap(URL.init(string:)) ?? URL(string: "http://localhost:5173")!
    }
    #else
    static let localMockURL = URL(string: "http://localhost:5173")!
    #endif
}
