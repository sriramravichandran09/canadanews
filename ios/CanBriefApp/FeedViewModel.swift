import Foundation

@MainActor
final class FeedViewModel: ObservableObject {
    @Published private(set) var cards: [NewsCard] = []
    @Published private(set) var isOffline = false

    private let client: CardFetching
    private var nextCursor: String?
    private var loading = false

    init(client: CardFetching = APIClient()) {
        self.client = client
    }

    func loadInitial() async { await loadPage(reset: true) }

    func prefetchIfNeeded(at index: Int) async {
        guard index >= cards.count - 5, nextCursor != nil, !loading else { return }
        await loadPage(reset: false)
    }

    func markViewed(index: Int) {}

    private func loadPage(reset: Bool) async {
        loading = true
        defer { loading = false }
        do {
            let page = try await client.fetchCards(
                city: nil, category: nil, cursor: reset ? nil : nextCursor
            )
            if reset { cards = page.items } else { cards.append(contentsOf: page.items) }
            nextCursor = page.nextCursor
            isOffline = false
        } catch {
            isOffline = true
        }
    }
}
