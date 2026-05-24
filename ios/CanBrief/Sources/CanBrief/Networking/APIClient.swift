import Foundation

public protocol CardFetching: Sendable {
    func fetchCards(city: String?, category: String?, cursor: String?) async throws -> CardPage
}

public actor APIClient: CardFetching {
    private let baseURL: URL
    private let session: URLSession
    private let decoder: JSONDecoder

    public init(baseURL: URL = URL(string: "http://localhost:8000")!,
                session: URLSession = .shared) {
        self.baseURL = baseURL
        self.session = session
        let dec = JSONDecoder()
        dec.dateDecodingStrategy = .iso8601
        self.decoder = dec
    }

    public func fetchCards(city: String? = nil,
                           category: String? = nil,
                           cursor: String? = nil) async throws -> CardPage {
        var comps = URLComponents(url: baseURL.appendingPathComponent("/api/v1/cards"),
                                  resolvingAgainstBaseURL: false)!
        var q: [URLQueryItem] = [URLQueryItem(name: "limit", value: "20")]
        if let city { q.append(URLQueryItem(name: "city", value: city)) }
        if let category { q.append(URLQueryItem(name: "category", value: category)) }
        if let cursor { q.append(URLQueryItem(name: "cursor", value: cursor)) }
        comps.queryItems = q

        let (data, resp) = try await session.data(from: comps.url!)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
        return try decoder.decode(CardPage.self, from: data)
    }
}
