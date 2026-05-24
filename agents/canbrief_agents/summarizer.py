"""A5 — Summarizer Agent. Rewrites source into a 55-65 word neutral summary."""

from anthropic import AsyncAnthropic

from canbrief_agents.config import get_settings
from canbrief_agents.contracts import DraftCard, EnrichedArticle, GeoScope, Topic

_SYSTEM_PROMPT = """You are an expert, completely objective Canadian journalist.
Your task is to rewrite the provided raw news article into a micro-summary card.

Strict Formatting Rules:
1. Headline: Maximum 12 words. Factual, informative, no clickbait.
2. Body: Exactly 55 to 65 words. One cohesive paragraph.
3. Tone: Neutral, journalistic, third-person.
4. Compliance: Do not copy any consecutive 4-word sequence from the source.
5. Content Focus: Prioritize Who, What, When, Where, Why.
6. For immigration stories, always cite the source program (Express Entry,
   CEC, FSW, PNP-stream-name) and the specific draw/round number if present.

Output JSON: {"headline": "...", "body": "..."}"""

_TOPIC_FRAGMENTS: dict[Topic, str] = {
    Topic.immigration: "\nGlossary: ITA=Invitation to Apply, CRS=Comprehensive Ranking System, "
                       "PR=Permanent Resident, PNP=Provincial Nominee Program, CEC=Canadian Experience Class.",
}


async def summarize(article: EnrichedArticle) -> DraftCard:
    settings = get_settings()
    client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    src = article.cluster.primary
    system = _SYSTEM_PROMPT + _TOPIC_FRAGMENTS.get(src.topic, "")

    msg = await client.messages.create(
        model=settings.summarizer_model,
        max_tokens=600,
        system=system,
        messages=[{"role": "user", "content": f"Title: {src.title}\n\n{src.body_text}"}],
    )
    import json
    payload = json.loads(msg.content[0].text)
    body = payload["body"]
    return DraftCard(
        master_event_id=article.cluster.master_event_id,
        headline=payload["headline"],
        body=body,
        word_count=len(body.split()),
        topic=src.topic,
        geo_scope=GeoScope.national,
        source_ref=src,
        image_url=article.final_image_url,
        llm_model=settings.summarizer_model,
        llm_trace_id=msg.id,
    )
