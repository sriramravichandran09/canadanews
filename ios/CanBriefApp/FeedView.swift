import SwiftUI

struct FeedView: View {
    @StateObject private var viewModel = FeedViewModel()

    var body: some View {
        ZStack {
            Color(.systemBackground).ignoresSafeArea()

            if viewModel.cards.isEmpty && !viewModel.isOffline {
                ProgressView()
            } else if viewModel.cards.isEmpty && viewModel.isOffline {
                OfflineState()
            } else {
                ScrollView(.vertical, showsIndicators: false) {
                    LazyVStack(spacing: 0) {
                        ForEach(Array(viewModel.cards.enumerated()), id: \.element.id) { index, card in
                            NewsCardView(card: card)
                                .containerRelativeFrame([.horizontal, .vertical])
                                .id(card.id)
                                .task { await viewModel.prefetchIfNeeded(at: index) }
                                .onAppear {
                                    UIImpactFeedbackGenerator(style: .soft).impactOccurred()
                                    viewModel.markViewed(index: index)
                                }
                        }
                    }
                    .scrollTargetLayout()
                }
                .scrollTargetBehavior(.paging)
                .ignoresSafeArea()
            }
        }
        .task { await viewModel.loadInitial() }
        .overlay(alignment: .top) {
            if viewModel.isOffline && !viewModel.cards.isEmpty {
                Text("Offline")
                    .font(.caption.bold())
                    .padding(.horizontal, 10).padding(.vertical, 4)
                    .background(Capsule().fill(.ultraThinMaterial))
                    .padding(.top, 8)
            }
        }
    }
}

private struct OfflineState: View {
    var body: some View {
        VStack(spacing: 12) {
            Image(systemName: "wifi.exclamationmark")
                .font(.system(size: 56, weight: .light))
                .foregroundStyle(.secondary)
            Text("You're offline")
                .font(.title2.bold())
            Text("Make sure the API is running:\nmake api")
                .font(.subheadline)
                .multilineTextAlignment(.center)
                .foregroundStyle(.secondary)
        }
        .padding(40)
    }
}
