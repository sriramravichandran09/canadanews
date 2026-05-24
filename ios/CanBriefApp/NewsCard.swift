import Foundation

struct NewsCard: Identifiable, Hashable, Decodable {
    let id: UUID
    let headline: String
    let summary: String
    let imageURL: URL?
    let originalURL: URL
    let category: String
    let cityTag: String?
    let publishedAt: Date
    let source: Source

    struct Source: Hashable, Decodable {
        let name: String
        let logoURL: URL?
        let reliabilityRating: Int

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

struct CardPage: Decodable {
    let items: [NewsCard]
    let nextCursor: String?
    let cachedUntil: Date

    enum CodingKeys: String, CodingKey {
        case items
        case nextCursor = "next_cursor"
        case cachedUntil = "cached_until"
    }
}
