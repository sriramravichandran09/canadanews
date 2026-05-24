"""A7 — Compliance Agent. Deterministic. No LLM.

Enforces the 8 Fair Dealing / Bill C-18 gates from canbrief_app_plan.md §3.3.
Legal defensibility requires this to fail the same way every time.
"""

import re

from canbrief_agents.contracts import DraftCard, GuardVerdict

_BANNED_PHRASES = (
    "you won't believe",
    "shocking",
    "devastating",
    "breaking the internet",
    "what happened next",
)


def _word_count(text: str) -> int:
    return len(text.split())


def _max_ngram_overlap(source: str, draft: str, n: int = 4) -> int:
    src_tokens = source.lower().split()
    draft_tokens = draft.lower().split()
    src_ngrams = {
        " ".join(src_tokens[i : i + n]) for i in range(len(src_tokens) - n + 1)
    }
    overlap = 0
    for i in range(len(draft_tokens) - n + 1):
        if " ".join(draft_tokens[i : i + n]) in src_ngrams:
            overlap += 1
    return overlap


def check(draft: DraftCard) -> GuardVerdict:
    gates: dict[str, bool] = {}
    failures: list[str] = []

    gates["word_count_55_65"] = 55 <= _word_count(draft.body) <= 65
    if not gates["word_count_55_65"]:
        failures.append(f"body word count {_word_count(draft.body)} outside 55-65")

    overlap = _max_ngram_overlap(draft.source_ref.body_text, draft.body, n=4)
    gates["no_4gram_copy"] = overlap == 0
    if not gates["no_4gram_copy"]:
        failures.append(f"{overlap} 4-word sequences copied from source")

    gates["attribution_present"] = bool(draft.source_ref.url) and draft.source_ref.source_id > 0
    if not gates["attribution_present"]:
        failures.append("missing source attribution")

    headline_words = _word_count(draft.headline)
    gates["headline_le_12_words"] = headline_words <= 12
    if not gates["headline_le_12_words"]:
        failures.append(f"headline is {headline_words} words")

    gates["headline_no_question"] = "?" not in draft.headline
    if not gates["headline_no_question"]:
        failures.append("headline contains '?'")

    gates["headline_no_all_caps"] = not re.search(r"\b[A-Z]{4,}\b", draft.headline)
    if not gates["headline_no_all_caps"]:
        failures.append("headline contains ALL-CAPS word")

    blob = (draft.headline + " " + draft.body).lower()
    gates["no_banned_phrases"] = not any(p in blob for p in _BANNED_PHRASES)
    if not gates["no_banned_phrases"]:
        failures.append("contains clickbait phrase")

    gates["geo_consistency"] = (
        draft.geo_scope.value == "National" or draft.city_tag is not None
    )
    if not gates["geo_consistency"]:
        failures.append(f"geo_scope={draft.geo_scope} but city_tag is null")

    return GuardVerdict(
        passed=all(gates.values()),
        gate_results=gates,
        failures=failures,
        reviewer="compliance",
    )
