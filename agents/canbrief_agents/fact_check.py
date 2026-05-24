"""A6 — Fact-Check / Anti-Hallucination Guard. Provider-agnostic."""

import json

from canbrief_agents.contracts import DraftCard, GuardVerdict
from canbrief_agents.llm import get_client, get_factcheck_model

_SYSTEM = """You are a forensic fact-checker for a Canadian news aggregator.
You receive an AI-written summary AND its source article. Extract every atomic claim
from the summary (names, numbers, dates, quoted phrases, causal assertions) and verify
each against the source text only. Do NOT use outside knowledge.

Output JSON: {"unsupported_claims": ["..."], "passed": true|false}
passed=true ONLY if unsupported_claims is empty."""


async def verify(draft: DraftCard) -> GuardVerdict:
    user = (
        f"SUMMARY:\nHeadline: {draft.headline}\nBody: {draft.body}\n\n"
        f"SOURCE:\n{draft.source_ref.body_text}"
    )
    resp = await get_client().complete_json(
        system=_SYSTEM,
        user=user,
        model=get_factcheck_model(),
        max_tokens=800,
    )
    payload = json.loads(resp.text)
    return GuardVerdict(
        passed=payload["passed"],
        failures=payload.get("unsupported_claims", []),
        reviewer="fact_check",
        gate_results={"all_claims_grounded": payload["passed"]},
    )
