"""LangGraph wiring for the CanBrief agent pipeline.

Run with:  python -m canbrief_agents.graph
"""

from __future__ import annotations

import asyncio
import logging
from typing import TypedDict

from canbrief_agents import compliance, dedup, enrichment, ingestion, orchestrator, tone
from canbrief_agents.contracts import (
    ClusteredArticle,
    DraftCard,
    EnrichedArticle,
    GuardVerdict,
    IngestionPlan,
    RawArticle,
)

log = logging.getLogger("canbrief.agents")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")


class PipelineState(TypedDict, total=False):
    plan: IngestionPlan
    raw: list[RawArticle]
    clusters: list[ClusteredArticle]
    enriched: list[EnrichedArticle]
    drafts: list[DraftCard]
    verdicts: dict[str, list[GuardVerdict]]  # keyed by master_event_id
    published: list[DraftCard]


async def run_once() -> PipelineState:
    state: PipelineState = {}

    state["plan"] = await orchestrator.plan_cycle(queue_depth=0, stale_sources=[])
    log.info("orchestrator: %d sources, %d topics", len(state["plan"].sources), len(state["plan"].topics))

    state["raw"] = await ingestion.ingest(state["plan"])
    log.info("ingestion: %d raw articles", len(state["raw"]))

    state["clusters"] = dedup.cluster(state["raw"])
    log.info("dedup: %d clusters from %d articles", len(state["clusters"]), len(state["raw"]))

    state["enriched"] = [await enrichment.enrich(c) for c in state["clusters"]]
    log.info("enrichment: %d enriched", len(state["enriched"]))

    # Summarization + guards run per-article. Skipped here in stub when no articles.
    drafts: list[DraftCard] = []
    verdicts: dict[str, list[GuardVerdict]] = {}
    published: list[DraftCard] = []

    for enr in state["enriched"]:
        try:
            from canbrief_agents import fact_check, summarizer
            draft = await summarizer.summarize(enr)
            drafts.append(draft)

            fact_v = await fact_check.verify(draft)
            comp_v = compliance.check(draft)
            tone_v = tone.classify(draft)
            verdicts[str(draft.master_event_id)] = [fact_v, comp_v, tone_v]

            if fact_v.passed and comp_v.passed and tone_v.passed:
                published.append(draft)
            else:
                failed = [v.reviewer for v in (fact_v, comp_v, tone_v) if not v.passed]
                log.warning("draft %s failed guards: %s", draft.master_event_id, failed)
        except Exception as exc:
            log.exception("draft pipeline failed: %s", exc)

    state["drafts"] = drafts
    state["verdicts"] = verdicts
    state["published"] = published

    log.info("run complete: %d drafts, %d published", len(drafts), len(published))
    return state


def main() -> None:
    asyncio.run(run_once())


if __name__ == "__main__":
    main()
