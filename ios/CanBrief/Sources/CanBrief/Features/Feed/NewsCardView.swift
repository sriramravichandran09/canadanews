import SwiftUI
import SafariServices

public struct NewsCardView: View {
    let card: NewsCard

    @State private var dragOffset: CGSize = .zero
    @State private var showSafari = false

    private let swipeLeftThreshold: CGFloat = -90

    public init(card: NewsCard) { self.card = card }

    public var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            heroImage
                .frame(height: 220)
                .clipped()

            VStack(alignment: .leading, spacing: 16) {
                Text(card.headline)
                    .font(.system(size: 26, weight: .bold))
                    .tracking(-0.4)
                    .foregroundStyle(.primary)
                    .lineLimit(3)

                Text(card.summary)
                    .font(.system(size: 17))
                    .lineSpacing(7)
                    .foregroundStyle(.secondary)

                Spacer(minLength: 0)

                Divider()

                footer
            }
            .padding(20)
        }
        .background(Color(.systemBackground))
        .offset(x: dragOffset.width)
        .opacity(1 - Double(min(abs(dragOffset.width) / 400, 0.4)))
        .gesture(dragGesture)
        .sheet(isPresented: $showSafari, onDismiss: resetOffset) {
            SafariView(url: card.originalURL).ignoresSafeArea()
        }
    }

    @ViewBuilder private var heroImage: some View {
        if let url = card.imageURL {
            AsyncImage(url: url) { phase in
                switch phase {
                case .success(let img): img.resizable().scaledToFill()
                default: Color(.tertiarySystemFill)
                }
            }
        } else {
            Color(.tertiarySystemFill)
        }
    }

    private var footer: some View {
        HStack(spacing: 8) {
            AsyncImage(url: card.source.logoURL) { $0.resizable() } placeholder: {
                Color.gray.opacity(0.2)
            }
            .frame(width: 18, height: 18)
            .clipShape(Circle())

            Text(card.source.name).font(.system(size: 13, weight: .medium))
            Text("·").foregroundStyle(.secondary)
            Text(card.publishedAt, style: .relative)
                .font(.system(size: 13))
                .foregroundStyle(.secondary)
            Spacer()
            Label("swipe to read", systemImage: "arrow.left")
                .font(.system(size: 11))
                .foregroundStyle(.tertiary)
                .labelStyle(.titleAndIcon)
        }
    }

    private var dragGesture: some Gesture {
        DragGesture()
            .onChanged { value in
                if abs(value.translation.width) > abs(value.translation.height) {
                    dragOffset = CGSize(width: min(0, value.translation.width), height: 0)
                }
            }
            .onEnded { value in
                if value.translation.width < swipeLeftThreshold {
                    UIImpactFeedbackGenerator(style: .rigid).impactOccurred()
                    withAnimation(.spring(response: 0.35, dampingFraction: 0.85)) {
                        dragOffset = CGSize(width: -UIScreen.main.bounds.width, height: 0)
                    }
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.28) {
                        showSafari = true
                    }
                } else {
                    withAnimation(.spring(response: 0.4, dampingFraction: 0.8)) {
                        dragOffset = .zero
                    }
                }
            }
    }

    private func resetOffset() {
        withAnimation(.spring(response: 0.4, dampingFraction: 0.85)) { dragOffset = .zero }
    }
}

struct SafariView: UIViewControllerRepresentable {
    let url: URL
    func makeUIViewController(context: Context) -> SFSafariViewController {
        let cfg = SFSafariViewController.Configuration()
        cfg.entersReaderIfAvailable = false
        return SFSafariViewController(url: url, configuration: cfg)
    }
    func updateUIViewController(_ uiViewController: SFSafariViewController, context: Context) {}
}
