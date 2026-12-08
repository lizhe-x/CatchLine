import SwiftUI

@main
struct CatchlineApp: App {
    @State private var store: SubscriptionStore
    @State private var captioner: Captioner
    @State private var faceToFace: FaceToFace

    init() {
        #if DEBUG
        SelfTest.bootstrap() // self-test hooks; nothing happens without its launch arguments
        #endif
        Prefs.migrateTheirLanguage()
        let store = SubscriptionStore()
        let api = APIClient()
        api.entitlementProvider = { await store.activeJWS }
        let captioner = Captioner(api: api)
        _store = State(initialValue: store)
        _captioner = State(initialValue: captioner)
        _faceToFace = State(initialValue: FaceToFace(captioner: captioner, player: SpeechPlayer(output: EngineAudioOutput()), api: api))
    }

    var body: some Scene {
        WindowGroup {
            CaptionScreen()
                .environment(store)
                .environment(captioner)
                .environment(faceToFace)
                .task {
                    await store.load()
                    await captioner.refreshPlan()
                }
                .onChange(of: store.activeJWS) {
                    Task { await captioner.refreshPlan() }
                }
        }
    }
}
