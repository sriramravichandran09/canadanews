"""Smoke test: prove the LLM provider abstraction works end-to-end.

Runs the Summarizer + Compliance + Tone agents on a hardcoded sample article.
No DB, no Docker, no MCP servers needed.

  python scripts/smoke_summarizer.py
"""

from __future__ import annotations

import asyncio
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

# Allow running without installing the package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agents"))

from dotenv import load_dotenv
load_dotenv()

from canbrief_agents import compliance, tone
from canbrief_agents.contracts import (
    ClusteredArticle,
    EnrichedArticle,
    RawArticle,
    Topic,
)
from canbrief_agents.config import get_settings
from canbrief_agents.summarizer import summarize


SAMPLE_BODY = """OTTAWA — Immigration, Refugees and Citizenship Canada announced
on Tuesday that it has issued 4,500 invitations to apply for permanent residence
in the latest Express Entry draw, round number 332. The Comprehensive Ranking
System cut-off score was 524, the department confirmed in a release. This round
targeted candidates in the Canadian Experience Class category, a stream designed
for temporary foreign workers and international graduates already living in
Canada. Minister Marc Miller said the focus on CEC candidates reflects ongoing
efforts to retain skilled workers who have already integrated into the Canadian
labour market. The department has now issued approximately 89,000 invitations
across all Express Entry streams so far this year, slightly below the same
period in 2024. The next draw is expected within two weeks, with category
selection to be announced in advance per the updated transparency policy
introduced earlier this spring."""


def make_sample() -> EnrichedArticle:
    url = "https://www.canada.ca/en/immigration-refugees-citizenship/news/2026/05/sample-draw.html"
    raw = RawArticle(
        source_id=6,
        topic=Topic.immigration,
        url=url,
        url_hash=hashlib.sha256(url.encode()).hexdigest(),
        title="Express Entry: 4,500 invitations issued in CEC-only draw",
        body_text=SAMPLE_BODY,
        published_at=datetime.now(timezone.utc),
        author="IRCC Communications",
    )
    cluster = ClusteredArticle(master_event_id=uuid4(), primary=raw)
    return EnrichedArticle(cluster=cluster, image_provenance="none")


async def main() -> int:
    s = get_settings()
    print(f"Provider:  {s.llm_provider}")
    print(f"API key:   {'set' if (s.google_api_key or s.anthropic_api_key) else 'MISSING'}")
    print("-" * 60)

    article = make_sample()
    print(f"Source article ({len(article.cluster.primary.body_text.split())} words):")
    print(f"  {article.cluster.primary.title}")
    print()

    print("Calling summarizer…")
    draft = await summarize(article)
    print()
    print(f"  Headline ({len(draft.headline.split())} words): {draft.headline}")
    print(f"  Body ({draft.word_count} words):")
    print(f"    {draft.body}")
    print(f"  Model: {draft.llm_model}")
    print()

    print("Running compliance gates…")
    comp = compliance.check(draft)
    for gate, ok in comp.gate_results.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {gate}")
    if comp.failures:
        print(f"  Failures: {comp.failures}")
    print()

    print("Running tone classifier…")
    t = tone.classify(draft)
    for gate, ok in t.gate_results.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {gate}")
    if t.failures:
        print(f"  Failures: {t.failures}")
    print()

    overall = comp.passed and t.passed
    print(f"Overall: {'READY FOR EDITOR' if overall else 'NEEDS REWORK'}")
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
