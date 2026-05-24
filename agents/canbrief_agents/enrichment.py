"""A4 — Enrichment Agent. Ensures every card has a usable hero image."""

from canbrief_agents.contracts import ClusteredArticle, EnrichedArticle


async def enrich(cluster: ClusteredArticle) -> EnrichedArticle:
    """Stub: passes the OG image through if present.

    Production calls mcp-image.fetch_og_image then falls back to
    mcp-image.generate(prompt, style='editorial_photo'). Refuses to generate
    images of identifiable people, officials, or active crime scenes.
    """
    img = cluster.primary.image_url
    return EnrichedArticle(
        cluster=cluster,
        final_image_url=img,
        image_provenance="og" if img else "none",
    )
