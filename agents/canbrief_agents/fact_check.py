"""A6 — Fact-Check / Anti-Hallucination Guard."""

import json

from anthropic import AsyncAnthropic

from canbrief_agents.config import get_settings
from canbrief_agents.contracts import DraftCard, GuardVerdict

_SYSTEM = """You are a forensic fact-checker for a Canadian news aggregator.
You receive an AI-written summary AND its source article. Extract every atomic claim
from the summary (names, numbers, dates, quoted phrases, causal assertions) and verify
each against the source text only. Do NOT use outside knowledge.

Output JSON: {"unsupported_claims": ["..."], "passed": true|false}
passed=true ONLY if unsupported_claims is empty."""


async def verify(draft: DraftCard) -> GuardVerdict:
    settings = get_settings()
    client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    user = (
        f"SUMMARY:\nHeadline: {draft.headline}\nBody: {draft.body}\n\n"
        f"SOURCE:\n{draft.source_ref.body_text}"
    )
    msg = await client.messages.create(
        model=settings.factcheck_model,
        max_tokens=800,
        system=_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    payload = json.loads(msg.content[0].text)
    return GuardVerdict(
        passed=payload["passed"],
        failures=payload.get("unsupported_claims", []),
        reviewer="fact_check",
        gate_results={"all_claims_grounded": payload["passed"]},
    )
