"""A1 — Orchestrator. Decides which sources to crawl this cycle."""

from canbrief_agents.contracts import IngestionPlan, Topic


async def plan_cycle(queue_depth: int, stale_sources: list[int]) -> IngestionPlan:
    """Deterministic baseline. Swap with an LLM call once we need judgement."""
    topics = [Topic.immigration, Topic.general, Topic.politics, Topic.housing, Topic.automotive]
    return IngestionPlan(
        sources=stale_sources or [1, 2, 3, 6],
        topics=topics,
        max_articles_per_source=10 if queue_depth < 20 else 5,
    )
