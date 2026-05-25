import SwiftUI
import SafariServices

struct NewsCardView: View {
    let card: NewsCard
    @State private var dragOffset: CGSize = .zero
    @State private var showSafari = false
    private let swipeLeftThreshold: CGFloat = -90

    var body: some View {
        VStack(spacing: 0) {
            hero
                .frame(maxWidth: .infinity)
                .frame(height: 260)
                .clipped()
                .overlay(alignment: .topLeading) {
                    Text(card.category.uppercased())
                        .font(.system(size: 11, weight: .semibold))
                        .tracking(0.6)
                        .foregroundStyle(.white)
                        .padding(.horizontal, 10).padding(.vertical, 4)
                        .background(Capsule().fill(.ultraThinMaterial.opacity(0.6)))
                        .padding(.horizontal, 16).padding(.top, 60)
                }

            VStack(alignment: .leading, spacing: 16) {
                Text(card.headline)
                    .font(.system(size: 26, weight: .bold))
                    .tracking(-0.4)
                    .foregroundStyle(.primary)
                    .lineLimit(3)
                    .multilineTextAlignment(.leading)
                    .frame(maxWidth: .infinity, alignment: .leading)

                Text(card.summary)
                    .font(.system(size: 17))
                    .lineSpacing(7)
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)

                Spacer(minLength: 0)

                Divider()

                footer
            }
            .padding(.horizontal, 20)
            .padding(.top, 20)
            .padding(.bottom, 36)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color(.systemBackground))
        .offset(x: dragOffset.width)
        .opacity(1 - Double(min(abs(dragOffset.width) / 400, 0.4)))
        .gesture(drag)
        .sheet(isPresented: $showSafari, onDismiss: reset) {
            SafariView(url: card.originalURL).ignoresSafeArea()
        }
    }

    @ViewBuilder private var hero: some View {
        if let url = card.imageURL {
            AsyncImage(url: url) { phase in
                switch phase {
                case .success(let img):
                    img.resizable().aspectRatio(contentMode: .fill)
                default:
                    LinearGradient(
                        colors: [Color(.tertiarySystemFill), Color(.secondarySystemBackground)],
                        startPoint: .topLeading, endPoint: .bottomTrailing
                    )
                }
            }
        } else {
            LinearGradient(
                colors: [Color.red.opacity(0.25), Color.orange.opacity(0.15)],
                startPoint: .topLeading, endPoint: .bottomTrailing
            )
        }
    }

    private var footer: some View {
        HStack(spacing: 8) {
            Circle()
                .fill(Color(red: 0.83, green: 0.18, blue: 0.18))
                .frame(width: 22, height: 22)
                .overlay(
                    Text(String(card.source.name.prefix(1)))
                        .font(.system(size: 12, weight: .bold))
                        .foregroundStyle(.white)
                )
            Text(card.source.name)
                .font(.system(size: 13, weight: .semibold))
                .foregroundStyle(.primary)
            Text("·").foregroundStyle(.secondary)
            Text(card.publishedAt, style: .relative)
                .font(.system(size: 13))
                .foregroundStyle(.secondary)
            Spacer()
            Label("read", systemImage: "arrow.left")
                .font(.system(size: 12, weight: .medium))
                .foregroundStyle(Color(red: 0.83, green: 0.18, blue: 0.18))
                .labelStyle(.titleAndIcon)
        }
    }

    private var drag: some Gesture {
        DragGesture()
            .onChanged { v in
                if abs(v.translation.width) > abs(v.translation.height) * 1.5 {
                    dragOffset = CGSize(width: min(0, v.translation.width), height: 0)
                }
            }
            .onEnded { v in
                if v.translation.width < swipeLeftThreshold {
                    UIImpactFeedbackGenerator(style: .rigid).impactOccurred()
                    withAnimation(.spring(response: 0.35, dampingFraction: 0.85)) {
                        dragOffset = CGSize(width: -UIScreen.main.bounds.width, height: 0)
                    }
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.28) { showSafari = true }
                } else {
                    withAnimation(.spring(response: 0.4, dampingFraction: 0.8)) { dragOffset = .zero }
                }
            }
    }

    private func reset() {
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
