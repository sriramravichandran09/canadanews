"""A8 — Tone & Bias Classifier.

Baseline: keyword heuristic over judgemental adjectives. Production swaps in a
fine-tuned DistilBERT classifier trained on editor rejections.
"""

from canbrief_agents.contracts import DraftCard, GuardVerdict

_LEADING_TERMS = (
    "brilliant", "disastrous", "outrageous", "stunning", "heroic",
    "tragic", "controversial", "radical", "extreme", "alarming",
)

_FIRST_SECOND_PERSON = (" i ", " we ", " our ", " you ", " your ")


def classify(draft: DraftCard) -> GuardVerdict:
    blob = (" " + draft.headline.lower() + " " + draft.body.lower() + " ")
    gates: dict[str, bool] = {}
    failures: list[str] = []

    hits = [t for t in _LEADING_TERMS if f" {t} " in blob]
    gates["no_leading_adjectives"] = not hits
    if hits:
        failures.append(f"leading adjectives: {', '.join(hits)}")

    person_hits = [p.strip() for p in _FIRST_SECOND_PERSON if p in blob]
    gates["third_person_only"] = not person_hits
    if person_hits:
        failures.append(f"first/second-person voice: {', '.join(person_hits)}")

    return GuardVerdict(
        passed=all(gates.values()),
        gate_results=gates,
        failures=failures,
        reviewer="tone",
    )
