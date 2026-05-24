import Foundation

@MainActor
public final class FeedViewModel: ObservableObject {
    @Published public private(set) var cards: [NewsCard] = []
    @Published public private(set) var isOffline = false

    private let client: CardFetching
    private var nextCursor: String?
    private var loading = false

    public init(client: CardFetching = APIClient()) {
        self.client = client
    }

    public func loadInitial() async {
        await loadPage(reset: true)
    }

    public func prefetchIfNeeded(at index: Int) async {
        guard index >= cards.count - 5, nextCursor != nil, !loading else { return }
        await loadPage(reset: false)
    }

    public func markViewed(index: Int) {
        // Hook for analytics; intentionally noop here.
    }

    private func loadPage(reset: Bool) async {
        loading = true
        defer { loading = false }
        do {
            let page = try await client.fetchCards(
                city: nil, category: nil, cursor: reset ? nil : nextCursor
            )
            if reset {
                cards = page.items
            } else {
                cards.append(contentsOf: page.items)
            }
            nextCursor = page.nextCursor
            isOffline = false
        } catch {
            isOffline = true
        }
    }
}
