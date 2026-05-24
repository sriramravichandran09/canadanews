import SwiftUI

struct FeedView: View {
    @StateObject private var viewModel = FeedViewModel()
    @State private var selectedIndex = 0

    var body: some View {
        GeometryReader { geo in
            TabView(selection: $selectedIndex) {
                ForEach(Array(viewModel.cards.enumerated()), id: \.element.id) { index, card in
                    NewsCardView(card: card)
                        .frame(width: geo.size.width, height: geo.size.height)
                        .rotationEffect(.degrees(-90))
                        .tag(index)
                        .task { await viewModel.prefetchIfNeeded(at: index) }
                }
            }
            .frame(width: geo.size.height, height: geo.size.width)
            .rotationEffect(.degrees(90), anchor: .topLeading)
            .offset(x: geo.size.width)
            .tabViewStyle(.page(indexDisplayMode: .never))
            .ignoresSafeArea()
            .animation(.spring(response: 0.42, dampingFraction: 0.88), value: selectedIndex)
            .onChange(of: selectedIndex) { _, newIndex in
                UIImpactFeedbackGenerator(style: .soft).impactOccurred()
                viewModel.markViewed(index: newIndex)
            }
        }
        .background(Color(.systemBackground))
        .task { await viewModel.loadInitial() }
        .overlay(alignment: .top) {
            if viewModel.isOffline {
                Text("Offline — start the API: make api")
                    .font(.caption.bold())
                    .padding(.horizontal, 10).padding(.vertical, 4)
                    .background(Capsule().fill(.ultraThinMaterial))
                    .padding(.top, 8)
            } else if viewModel.cards.isEmpty {
                ProgressView().padding(.top, 60)
            }
        }
    }
}
