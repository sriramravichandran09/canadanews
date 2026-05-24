import Foundation

public struct NewsCard: Identifiable, Hashable, Decodable {
    public let id: UUID
    public let headline: String
    public let summary: String
    public let imageURL: URL?
    public let originalURL: URL
    public let category: String
    public let cityTag: String?
    public let publishedAt: Date
    public let source: Source

    public struct Source: Hashable, Decodable {
        public let name: String
        public let logoURL: URL?
        public let reliabilityRating: Int

        enum CodingKeys: String, CodingKey {
            case name
            case logoURL = "logo_url"
            case reliabilityRating = "reliability_rating"
        }
    }

    enum CodingKeys: String, CodingKey {
        case id, headline, source, category
        case summary = "summary_body"
        case imageURL = "image_url"
        case originalURL = "original_url"
        case cityTag = "city_tag"
        case publishedAt = "published_at"
    }
}

public struct CardPage: Decodable {
    public let items: [NewsCard]
    public let nextCursor: String?
    public let cachedUntil: Date

    enum CodingKeys: String, CodingKey {
        case items
        case nextCursor = "next_cursor"
        case cachedUntil = "cached_until"
    }
}
