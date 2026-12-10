import SwiftUI

@main
struct SpikeApp: App {
    var body: some Scene {
        WindowGroup { ContentView() }
    }
}

struct ContentView: View {
    @StateObject private var runner = SpikeRunner()

    var body: some View {
        VStack(spacing: 8) {
            Text("Photo spikes").font(.headline)
            ScrollView(.horizontal, showsIndicators: false) {
                HStack {
                    button("0 Access", runner.spike0Access)
                    button("1 Nesting", runner.spike1Nesting)
                    button("2 Delete", runner.spike2Delete)
                    button("3 Scale", runner.spike3Scale)
                    button("5 Shared", runner.spike5Shared)
                    button("6 Unsorted", runner.spike6Unsorted)
                    button("7 Resurface", runner.spike7Aesthetics)
                    button("Cleanup", runner.cleanup)
                }
                .padding(.horizontal)
            }
            ScrollView {
                Text(runner.log)
                    .font(.system(.footnote, design: .monospaced))
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .textSelection(.enabled)
                    .padding()
            }
            .background(Color(.secondarySystemBackground))
            Button("Copy log") { UIPasteboard.general.string = runner.log }
                .buttonStyle(.borderedProminent)
                .padding(.bottom)
        }
    }

    private func button(_ title: String, _ action: @escaping () -> Void) -> some View {
        Button(title, action: action)
            .buttonStyle(.bordered)
            .disabled(runner.running)
    }
}
