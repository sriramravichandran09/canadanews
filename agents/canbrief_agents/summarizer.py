"""A5 — Summarizer Agent. Rewrites source into a 55-65 word neutral summary.

Provider-agnostic: uses whichever LLMClient the factory returns (gemini, anthropic, groq).
Includes a retry-with-feedback loop: when compliance gates fail, the specific
violations are fed back into a second LLM call. Crucial for free-tier models
that struggle to hit the exact word count first try.
"""

import json
import logging

from canbrief_agents import compliance
from canbrief_agents.contracts import DraftCard, EnrichedArticle, GeoScope, Topic
from canbrief_agents.llm import get_client, get_summarizer_model

log = logging.getLogger("canbrief.summarizer")

_SYSTEM_PROMPT = """You are an expert, completely objective Canadian journalist.
Rewrite the provided raw news article into a micro-summary card.

Strict Formatting Rules (NON-NEGOTIABLE):
1. Headline: Maximum 12 words. Factual, no clickbait, no questions, no ALL-CAPS words.
2. Body: TARGET 62 WORDS. Acceptable range is 55-65. Aim for the high end of the range.
3. Tone: Neutral, journalistic, third-person. No adjectives like "shocking", "stunning", "controversial".
4. Originality: Paraphrase. Do NOT reuse any 4-consecutive-word sequence from the source.
5. Content: Cover Who, What, When, Where, Why — plus one piece of supporting context
   (background, secondary fact, or attributed reaction) to reach the word target.

WORD-COUNT TECHNIQUE: write a 40-word skeleton covering W5, then add 1-2 sentences
of attributed context (e.g. "according to...", "the announcement follows...",
"officials added that...") to land in the 55-65 range.

EXAMPLE OUTPUT (62 words):
{"headline":"Express Entry issues 4,500 invitations in CEC-only round",
 "body":"Immigration officials in Ottawa sent 4,500 invitations to apply for permanent residence Tuesday, targeting candidates already in the Canadian Experience Class stream, with a cut-off score of 524. Minister Marc Miller said the focused round reflects efforts to retain skilled workers already in Canada. The department has now issued roughly 89,000 invitations across all streams this year."}

Output JSON ONLY (no markdown fences): {"headline": "...", "body": "..."}"""

_TOPIC_FRAGMENTS: dict[Topic, str] = {
    Topic.immigration: "\nGlossary: ITA=Invitation to Apply, CRS=Comprehensive Ranking System, "
                       "PR=Permanent Resident, PNP=Provincial Nominee Program, CEC=Canadian Experience Class.",
}


def _build_feedback(failures: list[str], previous_body: str) -> str:
    current_wc = len(previous_body.split())
    delta_instruction = ""
    if current_wc < 55:
        need = 62 - current_wc
        delta_instruction = (
            f"\nYour body has {current_wc} words. You need to ADD APPROXIMATELY {need} MORE WORDS. "
            f"Do this by appending 1-2 sentences of supporting context from the source: "
            f"a quote, an attributed reaction, background detail, or related secondary fact. "
            f"Target exactly 62 words total."
        )
    elif current_wc > 65:
        cut = current_wc - 62
        delta_instruction = (
            f"\nYour body has {current_wc} words. You need to REMOVE APPROXIMATELY {cut} WORDS. "
            f"Tighten phrasing, drop the least-essential clause. Target exactly 62 words total."
        )

    bullets = "\n".join(f"  - {f}" for f in failures)
    return (
        f"\n\n--- RETRY FEEDBACK ---\n"
        f"Your previous draft FAILED:\n{bullets}\n"
        f"Previous body: \"{previous_body}\"\n"
        f"{delta_instruction}\n"
        f"If '4-word sequences copied' is in the failures, rephrase every clause — change verb choice, "
        f"reorder subject/object, swap synonyms. Do not reuse any 4-word run from the source.\n"
        f"--- END FEEDBACK ---"
    )


def _build_draft(payload: dict, article: EnrichedArticle, model: str, trace_id: str) -> DraftCard:
    src = article.cluster.primary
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
        llm_model=model,
        llm_trace_id=trace_id,
    )


async def summarize(article: EnrichedArticle, *, max_retries: int = 2) -> DraftCard:
    """Summarize with a single feedback retry on compliance failure."""
    src = article.cluster.primary
    base_system = _SYSTEM_PROMPT + _TOPIC_FRAGMENTS.get(src.topic, "")
    user = f"Title: {src.title}\n\n{src.body_text}"
    model = get_summarizer_model()
    client = get_client()

    feedback = ""
    last_draft: DraftCard | None = None

    for attempt in range(max_retries + 1):
        system = base_system + feedback
        resp = await client.complete_json(system=system, user=user, model=model, max_tokens=800)
        try:
            payload = json.loads(resp.text)
        except json.JSONDecodeError:
            log.warning("attempt %d: malformed JSON, retrying", attempt)
            continue

        draft = _build_draft(payload, article, resp.model, resp.trace_id)
        last_draft = draft
        verdict = compliance.check(draft)
        if verdict.passed:
            if attempt > 0:
                log.info("compliance passed on retry %d", attempt)
            return draft

        feedback = _build_feedback(verdict.failures, draft.body)
        log.info("attempt %d failed: %s", attempt, verdict.failures)

    # All retries exhausted — return the last attempt; the guard verdicts
    # downstream will route it to the editor queue.
    assert last_draft is not None
    return last_draft
