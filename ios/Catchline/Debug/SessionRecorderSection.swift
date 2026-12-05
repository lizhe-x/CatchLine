#if DEBUG
// Debug builds only. The last section of Settings: "record this session".
// Strings are verbatim on purpose: debug-only text stays out of the string catalog.

import SwiftUI

struct SessionRecorderSection: View {
    @AppStorage(SessionRecorder.enabledKey) private var isOn = false
    @State private var recordings: [URL] = []
    @State private var shareItem: ShareItem?
    @State private var errorText: String?
    @State private var confirmDelete = false

    var body: some View {
        Section {
            Toggle(isOn: $isOn) { Text(verbatim: "录下这次会话（调试）") }
            if let latest = recordings.first {
                Button { share(latest) } label: {
                    Text(verbatim: "分享最近一次：\(latest.lastPathComponent)")
                }
                Button(role: .destructive) { confirmDelete = true } label: {
                    Text(verbatim: "删除全部录音（\(recordings.count) 个）")
                }
            }
            if let errorText { Text(verbatim: errorText).font(.footnote).foregroundStyle(.red) }
        } header: {
            Text(verbatim: "调试")
        } footer: {
            Text(verbatim: "打开后，每次开始字幕都会把麦克风声音和识别结果存到「文件」App →「我的 iPhone」→ CatchLine → SessionRecordings。只在调试版里有。")
        }
        .onAppear(perform: reload)
        .onChange(of: isOn) { reload() }
        .sheet(item: $shareItem) { item in ActivityView(items: [item.url]) }
        .confirmationDialog(Text(verbatim: "删除全部录音？"), isPresented: $confirmDelete, titleVisibility: .visible) {
            Button(role: .destructive) {
                try? FileManager.default.removeItem(at: SessionRecorder.recordingsDirectory)
                reload()
            } label: { Text(verbatim: "删除") }
        }
    }

    private func reload() {
        let urls = (try? FileManager.default.contentsOfDirectory(
            at: SessionRecorder.recordingsDirectory, includingPropertiesForKeys: nil, options: .skipsHiddenFiles)) ?? []
        recordings = urls.sorted { $0.lastPathComponent > $1.lastPathComponent }
    }

    private func share(_ folder: URL) {
        do {
            shareItem = ShareItem(url: try SessionRecordingArchive.zip(folder))
            errorText = nil
        } catch {
            errorText = error.localizedDescription
        }
    }
}

private struct ShareItem: Identifiable {
    let url: URL
    var id: URL { url }
}

private struct ActivityView: UIViewControllerRepresentable {
    let items: [Any]
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: items, applicationActivities: nil)
    }
    func updateUIViewController(_ controller: UIActivityViewController, context: Context) {}
}
#endif
