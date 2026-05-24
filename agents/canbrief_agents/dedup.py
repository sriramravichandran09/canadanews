"""A3 — Dedup / Cluster Agent. Deterministic. No LLM."""

from collections import defaultdict
from uuid import uuid4

from canbrief_agents.contracts import ClusteredArticle, RawArticle

_JACCARD_THRESHOLD = 0.6


def _shingles(text: str, n: int = 5) -> set[str]:
    tokens = text.lower().split()
    return {" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def cluster(articles: list[RawArticle]) -> list[ClusteredArticle]:
    """Group articles reporting the same event.

    Baseline: title-shingle Jaccard. Production adds embedding similarity
    (SentenceTransformer all-MiniLM-L6-v2) for the 0.6 < J < 0.88 grey zone.
    """
    by_hash: dict[str, RawArticle] = {a.url_hash: a for a in articles}
    unique = list(by_hash.values())
    shingles = {a.url_hash: _shingles(a.title) for a in unique}

    groups: dict[str, list[RawArticle]] = defaultdict(list)
    assigned: dict[str, str] = {}

    for art in unique:
        if art.url_hash in assigned:
            continue
        leader = art.url_hash
        assigned[leader] = leader
        groups[leader].append(art)
        for other in unique:
            if other.url_hash == leader or other.url_hash in assigned:
                continue
            if _jaccard(shingles[leader], shingles[other.url_hash]) >= _JACCARD_THRESHOLD:
                assigned[other.url_hash] = leader
                groups[leader].append(other)

    clustered: list[ClusteredArticle] = []
    for members in groups.values():
        members.sort(key=lambda a: a.source_id)
        primary = members[0]
        clustered.append(
            ClusteredArticle(
                master_event_id=uuid4(),
                primary=primary,
                duplicates=members[1:],
            )
        )
    return clustered
