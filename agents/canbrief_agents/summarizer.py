"""A5 — Summarizer Agent. Rewrites source into a 55-65 word neutral summary.

Provider-agnostic: uses whichever LLMClient the factory returns (gemini, anthropic, …).
"""

import json

from canbrief_agents.contracts import DraftCard, EnrichedArticle, GeoScope, Topic
from canbrief_agents.llm import get_client, get_summarizer_model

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
    src = article.cluster.primary
    system = _SYSTEM_PROMPT + _TOPIC_FRAGMENTS.get(src.topic, "")
    model = get_summarizer_model()

    resp = await get_client().complete_json(
        system=system,
        user=f"Title: {src.title}\n\n{src.body_text}",
        model=model,
        max_tokens=600,
    )
    payload = json.loads(resp.text)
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
        llm_model=resp.model,
        llm_trace_id=resp.trace_id,
    )
