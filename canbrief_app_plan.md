# CanBrief: Product Requirement Document & Launch Strategy
### A 1-Minute Micro-News App Tailored for the Canadian Landscape

---

## 1. Executive Summary & Market Opportunity

### The Concept
**CanBrief** is a mobile-first news aggregation platform designed for the Canadian market. It delivers bite-sized, 60-word news summaries styled as swipeable cards. Modeled after successful global paradigms like India's *Inshorts*, CanBrief addresses the modern consumer's shrinking attention span and the growing need for rapid, hyper-localized information — including a dedicated **Immigration** vertical covering IRCC announcements, Express Entry draws, PNP updates, and policy shifts.

### The Canadian Media Gap (Post-Bill C-18)
Canada's **Online News Act (Bill C-18)** led Meta to block all Canadian news links across Facebook and Instagram, while Google negotiated a fixed-payment model. This has fundamentally broken organic news discovery for millions of Canadians, particularly Gen Z, Millennials, and the ~500K new permanent residents arriving annually who rely on social platforms for local context.

CanBrief solves this fragmentation by acting as a modern, legally compliant gateway that aggregates, synthesizes, and directs traffic back to Canadian publishers, revitalizing local news discovery.

---

## 2. Regulatory & Legal Framework

### The Online News Act (Bill C-18) Compliance
* **Exemption Status:** Bill C-18 targets dominant digital platforms with an "extreme market power imbalance." Startup aggregators do not meet these thresholds and are exempt from mandatory bargaining.
* **Traffic Driver Model:** "Swipe Left to Read Full Story" loads the publisher's site inside `SFSafariViewController`, making CanBrief a net-positive traffic driver for publishers.

### Copyright Act & The "Fair Dealing" Exception
Operates under **Section 29.2 of the Canadian Copyright Act** (Fair Dealing for news reporting). Three operational rules:
1. **Transformation:** Summaries fully rewritten by AI, polished by human editors. No verbatim sentences.
2. **Attribution:** Publisher name, logo, and original author prominently displayed on the primary card.
3. **Proportionality:** Only core facts (Who, What, Where, When, Why) — no creative commentary or long-form prose.

---

## 3. Functional Requirements (BSA / PM View)

### 3.1 Critical User Stories — "Maya," 28, Toronto commuter

| # | As a... | I want to... | So that... | Acceptance Criteria |
|---|---------|--------------|------------|---------------------|
| US-01 | Commuter on the TTC subway | Swipe through pre-loaded news cards offline | I'm never staring at a spinner between stations | App caches ≥50 most-recent cards (incl. images) on last foreground sync; offline indicator shown in header. |
| US-02 | Recent permanent resident | Filter a dedicated "Immigration" feed for IRCC, Express Entry, and PNP news | I never miss a draw or rule change that affects my status | Immigration is a first-class tag at onboarding; user can pin it as default tab; push notification on high-priority IRCC bulletins. |
| US-03 | Torontonian who only cares about local | Set "GTA" as a municipal filter and have national stories de-prioritized | My feed feels relevant, not overwhelming | Geo-filter persists; feed ranking weights `city_tag` matches 3× over `geo_scope='National'`. |
| US-04 | Skeptical reader | See the source publisher and timestamp before I trust a summary | I can judge credibility in under one second | Publisher favicon + name + relative timestamp ("12 min ago") always visible in the card footer, never truncated. |
| US-05 | Sharer | Generate a clean shareable image of a card with a deep-link back to the app | My friends can read the summary and open the full app | Tap-to-share renders a 1080×1920 PNG with card content + QR/deep-link; share sheet opens within 300ms. |

### 3.2 Edge Cases

**RSS Feed Failures**
* **Soft failure (timeout, 5xx, malformed XML):** Worker retries with exponential backoff (30s → 2m → 10m → 1h). After 4 failures, source marked `degraded` in admin dashboard; alerting fires to ops.
* **Hard failure (404, DNS, cert revoked):** Source flagged `dead`, scraping paused for 24h, editor reviews whether the feed URL changed.
* **Stale feed (no new items in 6h during business hours):** Health-check ping; if other feeds from the same publisher are healthy, treated as normal news lull. Otherwise flagged.
* **Poisoned feed (e.g., suddenly returns sponsored/promo content):** Classifier on `<category>` and title patterns; quarantines suspect items into a separate `pending_review` bucket rather than the editor queue.

**Story Deduplication**
1. **URL canonicalization:** Strip UTM params, fragment, AMP suffixes; hash the result. Exact-match dedup at ingest.
2. **Title shingling:** 5-gram Jaccard similarity ≥ 0.6 → candidate duplicate.
3. **Embedding similarity:** SentenceTransformer (`all-MiniLM-L6-v2`) cosine ≥ 0.88 on first 500 chars → confirmed duplicate.
4. **Event clustering:** Confirmed duplicates grouped under a `master_event_id`. The card surfaced to users picks the source with the highest `reliability_rating`, and a "Also reported by: CBC, Global, CTV" chip is shown.
5. **Conflict resolution:** If two clustered sources disagree on a factual claim (e.g., death toll), the card is held for editor review with a diff view.

### 3.3 Content Moderation Workflow — Editor Pre-Publish Checklist

Every AI-generated draft must pass **all 8 gates** before the green "Approve & Publish" button is enabled in the dashboard. The button is programmatically disabled until each checkbox is ticked.

| # | Gate | Editor verifies... | Compliance basis |
|---|------|--------------------|------------------|
| 1 | **Word count** | Body is between 55–65 words (auto-counted, but editor confirms after any manual edit). | Fair Dealing proportionality |
| 2 | **No verbatim phrases** | Plagiarism checker shows 0 consecutive 4-word sequences matching the source. | Copyright Act s.29.2 |
| 3 | **Factual accuracy** | All names, numbers, dates, and place names in the summary appear in the source article. | Brand safety |
| 4 | **Neutral tone** | No adjectives implying judgement ("shocking," "devastating," "brilliant"); no first/second-person voice. | Editorial standard |
| 5 | **Attribution intact** | Publisher name, logo URL, and `original_url` resolve correctly; byline preserved if present. | Fair Dealing attribution |
| 6 | **Geo & category tags** | `city_tag` and `category` reflect the article (e.g., not auto-tagged "National" if it's a Calgary-only story). | UX relevance |
| 7 | **Headline integrity** | ≤12 words, no clickbait ("You won't believe…"), no questions, no ALL CAPS except acronyms. | Brand safety |
| 8 | **Sensitivity review** | If story involves violence, identifiable minors, active investigations, or unverified claims → escalate to senior editor; do not self-approve. | Legal / CBSC guidelines |

An audit log records `editor_id`, `gate_checks_json`, and `timestamp` on every publish for legal defensibility.

---

## 4. UI/UX Specification (HIG-Compliant)

### 4.1 Visual Hierarchy

**Card layout (full-screen, safe-area inset):**

```
┌─────────────────────────────────┐  ← safe area top
│  [Hero image 16:9, 220pt tall]  │
│                                  │
├─────────────────────────────────┤
│  20pt padding all sides          │
│                                  │
│  Headline                        │  SF Pro Display, Bold, 26pt, -0.4 tracking
│  (max 2 lines, line height 32pt) │  Color: Label (dynamic)
│                                  │
│  16pt vertical gap               │
│                                  │
│  Body — 55-65 word summary       │  SF Pro Text, Regular, 17pt
│  Line height 24pt, 3-line min    │  Color: SecondaryLabel
│                                  │
│  Flexible spacer                 │
│                                  │
│  ──────── divider 0.5pt ──────── │  Color: Separator
│                                  │
│  [○]  CBC News  ·  12 min ago    │  Footer: 13pt Medium
│        Toronto · Politics         │  13pt Regular SecondaryLabel
│                                          ↙ swipe to read │  Caption2, TertiaryLabel
└─────────────────────────────────┘  ← safe area bottom
```

**Spacing tokens (8-pt grid):**
* `spacing.xs = 4`, `sm = 8`, `md = 16`, `lg = 24`, `xl = 32`
* Card horizontal padding: `spacing.lg` (20pt — deliberate off-grid for thumb reach)
* Hero-to-headline gap: `spacing.lg`
* Headline-to-body gap: `spacing.md`

**Typography (SF Pro):**
| Element | Family | Weight | Size | Tracking |
|---------|--------|--------|------|----------|
| Headline | SF Pro Display | Bold | 26 | -0.4 |
| Body | SF Pro Text | Regular | 17 | 0 |
| Source name | SF Pro Text | Medium | 13 | 0 |
| Timestamp / tags | SF Pro Text | Regular | 13 | 0 |
| "Swipe to read" hint | SF Pro Text | Regular | 11 | +0.1 |

**Color palette (Dynamic, supports Light & Dark):**

| Token | Light | Dark | Use |
|-------|-------|------|-----|
| `bg.canvas` | `#FFFFFF` | `#000000` | Card background |
| `bg.elevated` | `#F2F2F7` | `#1C1C1E` | Sponsored/secondary surfaces |
| `text.primary` | `#1C1C1E` | `#F2F2F7` | Headline |
| `text.secondary` | `#3C3C43` @ 60% | `#EBEBF5` @ 60% | Body |
| `text.tertiary` | `#3C3C43` @ 30% | `#EBEBF5` @ 30% | Timestamps, hints |
| `accent.primary` | `#D32F2F` | `#FF6B6B` | Maple-red CTA, immigration tag |
| `separator` | `#3C3C43` @ 18% | `#54545899` | Hairline dividers |

All colors resolved through `Color(.dynamicColor)` — never hardcoded hex in views.

### 4.2 Gesture Map

| Gesture | Trigger threshold | Visual response | Behavioral response |
|---------|-------------------|-----------------|---------------------|
| **Swipe Up** | Vertical drag > 80pt OR velocity > 500pt/s | Current card translates upward with parallax (hero image moves 1.2×); next card scales `0.94 → 1.0`; subtle haptic `.soft` on commit | Advance `selectedIndex += 1`; prefetch card at `index + 3`; log `card_viewed` analytics |
| **Swipe Down** | Vertical drag > 80pt downward | Mirror of swipe-up | Decrement index; do not re-fire analytics if already seen |
| **Swipe Left** | Horizontal drag > 60pt leftward, < 30° from horizontal axis | Card slides out left over 280ms (`spring(response: 0.35, dampingFraction: 0.85)`); a placeholder Safari "chrome" fades in beneath | Present `SFSafariViewController` with `original_url`; haptic `.rigid`; on dismiss, return to same card (do NOT auto-advance) |
| **Long-press** | ≥ 500ms | Card scales to 0.97, shadow deepens | Reveal context menu: Share, Save, Report, Mute source |
| **Tap headline** | Single tap | Brief highlight | No-op (prevents accidental navigation — left-swipe is the only path to source) |

**Hint animation:** the "↙ swipe to read" arrow performs a 6pt horizontal oscillation every 4 seconds on the first 3 cards of a session, then stops (learned behavior).

### 4.3 Empty States

**No stories for selected city filter (e.g., "Halifax" with 0 today):**
```
┌─────────────────────────────────┐
│                                  │
│         [Subtle illustration —   │
│          stylized maple leaf     │
│          made of dots, 120pt]    │
│                                  │
│         Halifax is quiet today   │  Headline style, centered
│                                  │
│  No new stories in the last      │  Body, centered, secondary
│  6 hours. We'll notify you when  │
│  something breaks locally.       │
│                                  │
│  [ Browse Atlantic Canada → ]    │  Filled button, accent.primary
│  [ Adjust filters ]              │  Plain button, secondary
│                                  │
└─────────────────────────────────┘
```

**Other empty states:**
* **No network + no cache:** "You're offline. We'll have your briefing ready the moment you reconnect." + retry button.
* **Onboarding incomplete:** Hard gate — user cannot reach feed without selecting at least 1 province.
* **All caught up (read every card in the last 6h):** Celebratory state — "You're all caught up. Next briefing at 8:00 AM." Shows quiet maple-leaf animation; deep-link to Immigration or National if user wants to keep reading.

---

## 5. Agentic Backend Architecture (MCP-powered)

CanBrief's content pipeline is built as a **graph of role-based agents** that communicate over typed Pydantic contracts. Topic-specific data sources (immigration, housing, politics, automotive, general news) are *not* separate agents — they are **MCP servers** exposing tools that the Ingestion Agent invokes. Adding a new vertical = ship a new MCP server, zero new agents.

### 5.1 Why this design

| Concern | Topic-per-agent (rejected) | Role-based + MCP (chosen) |
|---|---|---|
| Adding "tech news" | New agent + new prompts + new evals | One new MCP server (~200 LOC) |
| Hallucination control | Duplicated across 5 fetchers | Single guard agent, one eval suite |
| Cost | 5× LLM calls for the same job | One LLM per role, MCP servers are deterministic Python |
| Domain specialization | Bakes into agent identity | Loaded as prompt fragments per source |

### 5.2 Agent topology

```
                          ┌──────────────────────┐
                          │  Orchestrator Agent  │  cron: */15 min
                          │  (planner)           │  Claude Haiku 4.5
                          └──────────┬───────────┘
                                     │ emits IngestionPlan
            ┌────────────────────────┼────────────────────────┐
            ▼                        ▼                        ▼
   ┌─────────────────┐    ┌──────────────────┐    ┌────────────────────┐
   │ Ingestion Agent │───▶│  Dedup / Cluster │───▶│ Enrichment Agent   │
   │  Haiku 4.5      │    │  Agent (no LLM,  │    │  (image + OG meta) │
   │  + 6 MCP servers│    │  pgvector + rules│    │  Haiku 4.5         │
   └─────────────────┘    └──────────────────┘    └──────────┬─────────┘
                                                              │
                                                              ▼
                                                  ┌──────────────────────┐
                                                  │ Summarizer Agent     │
                                                  │ Sonnet 4.6           │
                                                  │ (60-word rewriter)   │
                                                  └──────────┬───────────┘
                                                             │
                          ┌──────────────────────────────────┼──────────────────────────────────┐
                          ▼                                  ▼                                  ▼
              ┌────────────────────────┐      ┌────────────────────────┐      ┌────────────────────────┐
              │ Fact-Check Guard       │      │ Compliance Agent       │      │ Tone & Bias Classifier │
              │ Sonnet 4.6             │      │ (deterministic — no    │      │ (small fine-tuned      │
              │ (source-grounded       │      │  LLM. Runs 8 Fair      │      │  DistilBERT, no LLM)   │
              │  claim verification)   │      │  Dealing gates)        │      │                        │
              └───────────┬────────────┘      └────────────┬───────────┘      └────────────┬───────────┘
                          └──────────────────┬─────────────┴────────────────────────────────┘
                                             ▼
                          ┌────────────────────────────────┐
                          │  Editor HITL Queue (Postgres)  │  status='pending'
                          └────────────────┬───────────────┘
                                           ▼ human approves
                          ┌────────────────────────────────┐
                          │  /api/v1/cards (FastAPI)       │
                          └────────────────┬───────────────┘
                                           ▼
                          ┌────────────────────────────────┐
                          │       iOS SwiftUI App          │
                          └────────────────────────────────┘
```

### 5.3 Runtime

* **Orchestration:** LangGraph (Python). Each agent is a node; edges carry typed Pydantic payloads.
* **State store:** Postgres (`agent_runs`, `agent_events` tables). Every transition persisted for replay and audit.
* **MCP transport:** `stdio` for local dev, `streamable-http` in production (each MCP server is its own container).
* **LLM tier:** Haiku 4.5 for high-volume routine work (planning, ingestion routing, enrichment). Sonnet 4.6 reserved for summarization and fact-checking where quality dominates cost.
* **Determinism where possible:** Dedup, compliance gates, and tone classification are **not** LLMs — they're deterministic Python so they can be unit-tested and never hallucinate.

---

## 5a. Agent & MCP Server Catalogue

### 5a.1 Shared contracts

```python
# canbrief/agents/contracts.py
from datetime import datetime
from enum import Enum
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, HttpUrl


class Topic(str, Enum):
    general = "general"
    immigration = "immigration"
    politics = "politics"
    housing = "housing"
    automotive = "automotive"


class RawArticle(BaseModel):
    source_id: int
    topic: Topic
    url: HttpUrl
    url_hash: str
    title: str
    body_text: str = Field(min_length=200)
    published_at: datetime
    author: str | None = None
    image_url: HttpUrl | None = None


class ClusteredArticle(BaseModel):
    master_event_id: UUID
    primary: RawArticle
    duplicates: list[RawArticle] = []
    similarity_scores: dict[str, float] = {}


class DraftCard(BaseModel):
    master_event_id: UUID
    headline: str = Field(max_length=150)
    body: str
    word_count: int
    topic: Topic
    city_tag: str | None
    source_ref: RawArticle
    image_url: HttpUrl | None
    llm_model: str
    llm_trace_id: str


class GuardVerdict(BaseModel):
    passed: bool
    gate_results: dict[str, bool]
    failures: list[str] = []
    reviewer: Literal["fact_check", "compliance", "tone"]
```

Every inter-agent message validates against these models — a malformed payload halts the run and pages ops rather than silently producing bad cards.

### 5a.2 Agent specifications

#### A1 — Orchestrator
* **Role:** Decide which topics to crawl this cycle based on freshness, source-health, and editor queue depth.
* **Model:** Haiku 4.5 (cheap, fast).
* **Inputs:** Last successful run per source, current queue size.
* **Outputs:** `IngestionPlan(sources=[...], max_articles_per_source=N)`.
* **System prompt (excerpt):**
  > You are the orchestrator for a Canadian news pipeline. Every 15 minutes you decide which sources to crawl. Prioritize: (1) IRCC immigration sources if any have not been crawled in 2 hours, (2) breaking-news sources if the editor queue has < 20 pending cards, (3) round-robin across remaining topics. Output a JSON IngestionPlan only.

#### A2 — Ingestion Agent
* **Role:** Call the right MCP server per topic, normalize results into `RawArticle`.
* **Model:** Haiku 4.5.
* **MCP tools available:**
  - `mcp-news-rss.fetch_feed(source_id, since)` — CBC, CTV, Global, Globe, Star, La Presse
  - `mcp-ircc.list_announcements(since)` + `mcp-ircc.get_express_entry_draws()`
  - `mcp-parliament.recent_bills()` + `mcp-parliament.hansard_today()`
  - `mcp-housing.crea_hpi_releases()` + `mcp-housing.cmhc_bulletins()`
  - `mcp-automotive.oem_press(brand)` + `mcp-automotive.desrosiers_reports()`
  - `mcp-extractor.extract_main_text(url)` — Trafilatura wrapper
* **Why an LLM at all here?** Source selection within a topic (e.g., which OEM press releases are newsworthy vs routine recall paperwork) benefits from judgement. Pure extraction is deterministic in the MCP server.

#### A3 — Dedup / Cluster Agent
* **Role:** Group articles reporting the same event.
* **Model:** None. Deterministic.
* **Pipeline:** URL canonicalization → 5-gram title Jaccard ≥ 0.6 candidate → `all-MiniLM-L6-v2` embedding cosine ≥ 0.88 confirmed → assign `master_event_id`, pick highest `reliability_rating` as primary.
* **Output:** `ClusteredArticle`.

#### A4 — Enrichment Agent
* **Role:** Ensure every card has a usable hero image and clean OpenGraph metadata.
* **Model:** Haiku 4.5 (only when generation is needed).
* **MCP tools:**
  - `mcp-image.fetch_og_image(url)` — try the publisher's OG image first
  - `mcp-image.generate(prompt, style="editorial_photo")` — Stability AI fallback, only if OG image is missing/low-res/copyrighted-stock
* **Guard:** Agent must never generate images of identifiable real people, government officials, or active crime scenes. Hard-coded refusals in the MCP server.

#### A5 — Summarizer Agent
* **Role:** Rewrite source into a 55–65 word neutral summary + ≤12-word headline.
* **Model:** Sonnet 4.6.
* **System prompt:** the existing prompt in §7, with topic-aware fragments injected (e.g., when `topic == immigration`, append the IRCC glossary so "ITA / CRS / PNP / NOC" stay accurate).
* **Output:** `DraftCard`.

#### A6 — Fact-Check / Anti-Hallucination Guard
* **Role:** Reject any draft containing a claim not grounded in the source.
* **Model:** Sonnet 4.6 with extended thinking enabled.
* **Method:** Extracts atomic claims from the draft (names, numbers, dates, quoted phrases, causal assertions) and verifies each against `source_ref.body_text` via grounded retrieval. Any unsupported claim → `passed=False`.
* **Output:** `GuardVerdict(reviewer="fact_check")`.
* **Critical rule:** This agent never sees the *headline only* — it always gets the source text in the same context to prevent confabulation about what the source said.

#### A7 — Compliance Agent
* **Role:** Programmatically enforce the 8 Fair Dealing / Bill C-18 gates from §3.3.
* **Model:** None. Deterministic Python.
* **Checks:**
  1. `55 ≤ word_count(body) ≤ 65`
  2. `max_consecutive_ngram_overlap(source.body_text, draft.body, n=4) == 0`
  3. attribution fields populated (`source.name`, `source.logo_url`, `original_url` resolvable)
  4. headline ≤ 12 words, no `?`, no all-caps
  5. `original_url` returns 200 OK
  6. `city_tag` non-null if `geo_scope != 'National'`
  7. no presence of banned phrases ("you won't believe", "shocking", …)
  8. sensitivity classifier flag absent (violence / minors / active investigation)
* **Output:** `GuardVerdict(reviewer="compliance")`.
* **Why no LLM:** legal defensibility. A deterministic rule that fails the same way every time is auditable; an LLM gate that "usually" passes is not.

#### A8 — Tone & Bias Classifier
* **Role:** Catch judgemental language the summarizer might slip in.
* **Model:** Fine-tuned DistilBERT (CPU inference, ~5ms/call).
* **Training data:** ~3K editor rejections from the HITL queue, labeled "neutral" vs "leading."
* **Output:** `GuardVerdict(reviewer="tone")`. On `passed=False`, payload returns to A5 for one rewrite attempt, then escalates to editor if it fails again.

### 5a.3 MCP server pattern

Every topic MCP server follows the same shape — small, testable, no LLM inside:

```python
# mcp-ircc/server.py
from mcp.server.fastmcp import FastMCP
import httpx, datetime as dt

mcp = FastMCP("ircc")

@mcp.tool()
async def list_announcements(since_iso: str) -> list[dict]:
    """Return IRCC news-room items published after `since_iso`."""
    since = dt.datetime.fromisoformat(since_iso)
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get("https://www.canada.ca/api/rss/ircc-news")
        r.raise_for_status()
    return _parse_and_filter(r.content, since)

@mcp.tool()
async def get_express_entry_draws(limit: int = 5) -> list[dict]:
    """Most recent Express Entry rounds with CRS cutoffs and ITA counts."""
    ...

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
```

The Ingestion Agent never sees raw HTML — it sees clean, validated tool outputs. This keeps the agent's context window small and its decisions cheap.

### 5a.4 Failure & retry semantics

| Failure | Handling |
|---|---|
| MCP server timeout | Ingestion Agent retries 2×; persistent failure marks source `degraded` |
| Summarizer returns invalid JSON | Reroute to a stricter Sonnet call with `response_format` enforced; max 2 retries |
| Fact-check rejects draft | One regeneration attempt with the failing claims appended to prompt as "do not include"; second failure → drop article (do not escalate; not worth editor time) |
| Compliance fails | Always escalate to editor with the gate report — do not auto-rewrite (preserves audit trail) |
| Tone fails twice | Escalate to editor |
| Agent crashes mid-run | LangGraph checkpoint replays from last persisted node |

---

## 5b. Public API (FastAPI)

The FastAPI service is now thin — it only serves the iOS app and the HITL dashboard. All content production happens in the agent graph upstream.

### 5b.1 Async RSS Scraper Engine (deprecated — see §5a.3)

The standalone scraper below is retained for reference; in production it lives inside `mcp-news-rss`.

```python
# canbrief/ingestion/scraper.py
from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

import httpx
import trafilatura
from defusedxml import ElementTree as ET


@dataclass(frozen=True, slots=True)
class RawArticle:
    source_id: int
    url: str
    title: str
    raw_html: str
    extracted_text: str
    published_at: datetime
    url_hash: str


class FeedFetchError(Exception):
    """Raised when a feed cannot be retrieved or parsed."""


class RSSScraper:
    """Async RSS ingestion. One instance per worker; reuses an HTTP/2 client."""

    def __init__(self, *, timeout_s: float = 10.0, max_concurrency: int = 16) -> None:
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_s),
            http2=True,
            follow_redirects=True,
            headers={"User-Agent": "CanBriefBot/1.0 (+https://canbrief.ca/bot)"},
        )
        self._sem = asyncio.Semaphore(max_concurrency)

    async def close(self) -> None:
        await self._client.aclose()

    async def fetch_feed(self, source_id: int, feed_url: str) -> list[RawArticle]:
        try:
            resp = await self._client.get(feed_url)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise FeedFetchError(f"feed unreachable: {feed_url}") from exc

        try:
            root = ET.fromstring(resp.content)
        except ET.ParseError as exc:
            raise FeedFetchError(f"malformed feed: {feed_url}") from exc

        items = root.iterfind(".//item") or root.iterfind(".//{*}entry")
        article_urls = [self._extract_link(item) for item in items]
        article_urls = [u for u in article_urls if u]

        tasks = [self._fetch_article(source_id, url) for url in article_urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return [r for r in results if isinstance(r, RawArticle)]

    async def _fetch_article(self, source_id: int, url: str) -> RawArticle | None:
        async with self._sem:
            try:
                resp = await self._client.get(url)
                resp.raise_for_status()
            except httpx.HTTPError:
                return None

            html = resp.text
            extracted = trafilatura.extract(
                html,
                favor_precision=True,
                include_comments=False,
                include_tables=False,
            )
            if not extracted or len(extracted) < 200:
                return None  # noise / paywall / 404 redirect

            title = trafilatura.extract_metadata(html).title or url
            published = trafilatura.extract_metadata(html).date
            published_dt = (
                datetime.fromisoformat(published).astimezone(timezone.utc)
                if published else datetime.now(timezone.utc)
            )

            return RawArticle(
                source_id=source_id,
                url=self._canonicalize(url),
                title=title.strip(),
                raw_html=html,
                extracted_text=extracted,
                published_at=published_dt,
                url_hash=hashlib.sha256(self._canonicalize(url).encode()).hexdigest(),
            )

    @staticmethod
    def _canonicalize(url: str) -> str:
        from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode
        p = urlparse(url)
        tracking = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "fbclid", "gclid"}
        clean_qs = urlencode([(k, v) for k, v in parse_qsl(p.query) if k.lower() not in tracking])
        return urlunparse(p._replace(query=clean_qs, fragment=""))

    @staticmethod
    def _extract_link(item) -> str | None:
        link = item.findtext("link") or item.findtext("{*}link")
        if link:
            return link.strip()
        link_el = item.find("{*}link")
        return link_el.get("href") if link_el is not None else None
```

### 5.2 Paginated Feed Endpoint (`/api/v1/cards`)

```python
# canbrief/api/v1/cards.py
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from canbrief.db.session import get_session
from canbrief.db.models import NewsCard, NewsSource

router = APIRouter(prefix="/api/v1", tags=["cards"])


class GeoScope(str, Enum):
    national = "National"
    provincial = "Provincial"
    municipal = "Municipal"


class SourceOut(BaseModel):
    name: str
    logo_url: HttpUrl | None
    reliability_rating: int


class CardOut(BaseModel):
    id: UUID
    headline: str = Field(max_length=150)
    summary_body: str
    image_url: HttpUrl | None
    category: str
    geo_scope: GeoScope
    city_tag: str | None
    published_at: datetime
    original_url: HttpUrl
    source: SourceOut


class CardPage(BaseModel):
    items: list[CardOut]
    next_cursor: str | None  # opaque base64 of (published_at, id)
    cached_until: datetime


class FeedFilters(BaseModel):
    city: str | None = Field(default=None, max_length=100, examples=["Toronto"])
    province: str | None = Field(default=None, max_length=50)
    category: str | None = Field(default=None, max_length=50, examples=["Immigration"])
    limit: int = Field(default=20, ge=1, le=50)
    cursor: str | None = None


def _decode_cursor(cursor: str | None) -> tuple[datetime, UUID] | None:
    if not cursor:
        return None
    import base64, json
    raw = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    return datetime.fromisoformat(raw["p"]), UUID(raw["i"])


def _encode_cursor(card: NewsCard) -> str:
    import base64, json
    payload = json.dumps({"p": card.published_at.isoformat(), "i": str(card.id)})
    return base64.urlsafe_b64encode(payload.encode()).decode()


@router.get(
    "/cards",
    response_model=CardPage,
    status_code=status.HTTP_200_OK,
    summary="Paginated, geo-filtered news feed",
)
async def list_cards(
    filters: Annotated[FeedFilters, Query()],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CardPage:
    stmt = (
        select(NewsCard, NewsSource)
        .join(NewsSource, NewsSource.id == NewsCard.source_id)
        .where(NewsCard.status == "published")
        .order_by(NewsCard.published_at.desc(), NewsCard.id.desc())
        .limit(filters.limit + 1)  # +1 to know if there's a next page
    )

    if filters.category:
        stmt = stmt.where(NewsCard.category == filters.category)
    if filters.city:
        stmt = stmt.where(NewsCard.city_tag == filters.city)
    elif filters.province:
        stmt = stmt.where(NewsCard.geo_scope.in_([GeoScope.provincial, GeoScope.national]))

    if (decoded := _decode_cursor(filters.cursor)) is not None:
        cut_ts, cut_id = decoded
        stmt = stmt.where(
            (NewsCard.published_at < cut_ts)
            | ((NewsCard.published_at == cut_ts) & (NewsCard.id < cut_id))
        )

    rows = (await session.execute(stmt)).all()
    has_more = len(rows) > filters.limit
    rows = rows[: filters.limit]

    items = [
        CardOut(
            id=card.id,
            headline=card.headline,
            summary_body=card.summary_body,
            image_url=card.image_url,
            category=card.category,
            geo_scope=card.geo_scope,
            city_tag=card.city_tag,
            published_at=card.published_at,
            original_url=card.original_url,
            source=SourceOut(
                name=source.name,
                logo_url=source.logo_url,
                reliability_rating=source.reliability_rating,
            ),
        )
        for card, source in rows
    ]

    from datetime import timedelta
    return CardPage(
        items=items,
        next_cursor=_encode_cursor(rows[-1][0]) if has_more and rows else None,
        cached_until=datetime.utcnow() + timedelta(minutes=2),
    )
```

**Database session helper** (sketch):
```python
# canbrief/db/session.py
from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine, AsyncSession

engine = create_async_engine(DATABASE_URL, pool_size=20, max_overflow=10, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as s:
        yield s
```

---

## 6. iOS Implementation (SwiftUI)

### 6.1 Vertical Paging Feed Container

```swift
// CanBrief/Features/Feed/FeedView.swift
import SwiftUI

struct FeedView: View {
    @StateObject private var viewModel = FeedViewModel()
    @State private var selectedIndex = 0

    var body: some View {
        GeometryReader { geo in
            TabView(selection: $selectedIndex) {
                ForEach(Array(viewModel.cards.enumerated()), id: \.element.id) { index, card in
                    NewsCardView(card: card)
                        .frame(width: geo.size.width, height: geo.size.height)
                        .rotationEffect(.degrees(-90))           // rotate cards so horizontal TabView paginates vertically
                        .tag(index)
                        .task { await viewModel.prefetchIfNeeded(at: index) }
                }
            }
            .frame(width: geo.size.height, height: geo.size.width)
            .rotationEffect(.degrees(90), anchor: .topLeading)   // rotate container so layout reads top-to-bottom
            .offset(x: geo.size.width)
            .tabViewStyle(.page(indexDisplayMode: .never))
            .ignoresSafeArea()
            .animation(.spring(response: 0.42, dampingFraction: 0.88), value: selectedIndex)
            .onChange(of: selectedIndex) { _, newIndex in
                UIImpactFeedbackGenerator(style: .soft).impactOccurred()
                viewModel.markViewed(index: newIndex)
            }
        }
        .background(Color(.systemBackground))
        .task { await viewModel.loadInitial() }
        .overlay(alignment: .top) {
            if viewModel.isOffline { OfflineBadge() }
        }
    }
}
```

> **Why the rotation trick:** SwiftUI's `TabView(.page)` only paginates horizontally. Rotating the container 90° + each child -90° gives true full-screen vertical paging with zero layout jank — Apple's own Photos app uses an analogous technique.

### 6.2 NewsCardView — Data Mapping & Left-Swipe to Safari

```swift
// CanBrief/Features/Feed/NewsCardView.swift
import SwiftUI
import SafariServices

struct NewsCardView: View {
    let card: NewsCard

    @State private var dragOffset: CGSize = .zero
    @State private var showSafari = false

    private let swipeLeftThreshold: CGFloat = -90

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            AsyncImage(url: card.imageURL) { phase in
                switch phase {
                case .success(let img):
                    img.resizable().scaledToFill()
                case .failure:
                    Color(.tertiarySystemFill)
                case .empty:
                    Color(.tertiarySystemFill).overlay(ProgressView())
                @unknown default:
                    Color(.tertiarySystemFill)
                }
            }
            .frame(height: 220)
            .clipped()

            VStack(alignment: .leading, spacing: 16) {
                Text(card.headline)
                    .font(.system(size: 26, weight: .bold, design: .default))
                    .tracking(-0.4)
                    .foregroundStyle(.primary)
                    .lineLimit(3)

                Text(card.summary)
                    .font(.system(size: 17))
                    .lineSpacing(7)
                    .foregroundStyle(.secondary)

                Spacer(minLength: 0)

                Divider()

                HStack(spacing: 8) {
                    AsyncImage(url: card.source.logoURL) { $0.resizable() } placeholder: { Color.gray.opacity(0.2) }
                        .frame(width: 18, height: 18)
                        .clipShape(Circle())

                    Text(card.source.name)
                        .font(.system(size: 13, weight: .medium))
                    Text("·")
                    Text(card.publishedAt, style: .relative)
                        .font(.system(size: 13))
                        .foregroundStyle(.secondary)
                    Spacer()
                    Label("swipe to read", systemImage: "arrow.left")
                        .font(.system(size: 11))
                        .foregroundStyle(.tertiary)
                        .labelStyle(.titleAndIcon)
                }
            }
            .padding(20)
        }
        .background(Color(.systemBackground))
        .offset(x: dragOffset.width)
        .opacity(1 - Double(min(abs(dragOffset.width) / 400, 0.4)))
        .gesture(
            DragGesture()
                .onChanged { value in
                    // Only respond to leftward horizontal drags; let TabView own vertical
                    if abs(value.translation.width) > abs(value.translation.height) {
                        dragOffset = CGSize(width: min(0, value.translation.width), height: 0)
                    }
                }
                .onEnded { value in
                    if value.translation.width < swipeLeftThreshold {
                        UIImpactFeedbackGenerator(style: .rigid).impactOccurred()
                        withAnimation(.spring(response: 0.35, dampingFraction: 0.85)) {
                            dragOffset = CGSize(width: -UIScreen.main.bounds.width, height: 0)
                        }
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.28) {
                            showSafari = true
                        }
                    } else {
                        withAnimation(.spring(response: 0.4, dampingFraction: 0.8)) {
                            dragOffset = .zero
                        }
                    }
                }
        )
        .sheet(isPresented: $showSafari, onDismiss: {
            withAnimation(.spring(response: 0.4, dampingFraction: 0.85)) {
                dragOffset = .zero
            }
        }) {
            SafariView(url: card.originalURL)
                .ignoresSafeArea()
        }
    }
}

struct SafariView: UIViewControllerRepresentable {
    let url: URL
    func makeUIViewController(context: Context) -> SFSafariViewController {
        let config = SFSafariViewController.Configuration()
        config.entersReaderIfAvailable = false
        let vc = SFSafariViewController(url: url, configuration: config)
        vc.preferredControlTintColor = UIColor(named: "AccentMapleRed")
        return vc
    }
    func updateUIViewController(_ uiViewController: SFSafariViewController, context: Context) {}
}
```

### 6.3 Domain Model

```swift
struct NewsCard: Identifiable, Hashable, Decodable {
    let id: UUID
    let headline: String
    let summary: String
    let imageURL: URL?
    let originalURL: URL
    let category: String
    let cityTag: String?
    let publishedAt: Date
    let source: Source

    struct Source: Hashable, Decodable {
        let name: String
        let logoURL: URL?
        let reliabilityRating: Int
    }
}
```

---

## 7. System Architecture Summary

End-to-end view spanning the agent graph (§5/§5a), persistence, and clients:

```
   ┌──────────────────────────────────────────────────────────────┐
   │                    MCP TOOL SERVERS                          │
   │  news-rss · ircc · parliament · housing · automotive ·       │
   │  extractor · image                                           │
   └──────────────────────────────┬───────────────────────────────┘
                                  │ tool calls (stdio / streamable-http)
                                  ▼
   ┌──────────────────────────────────────────────────────────────┐
   │                  AGENT GRAPH (LangGraph)                     │
   │  Orchestrator → Ingestion → Dedup → Enrichment →             │
   │  Summarizer → [Fact-Check ∥ Compliance ∥ Tone] → HITL queue  │
   └──────────────────────────────┬───────────────────────────────┘
                                  │ status='published'
                                  ▼
   ┌──────────────────────────────────────────────────────────────┐
   │   PostgreSQL (pgvector) · Redis · S3 (images) · OTel traces  │
   └──────────────────────────────┬───────────────────────────────┘
                                  ▼
   ┌──────────────────────────────────────────────────────────────┐
   │  FastAPI /api/v1/cards          Next.js Editor Dashboard     │
   └────────────┬───────────────────────────┬─────────────────────┘
                ▼                           ▼
        iOS SwiftUI App                Human Editors
        (+ SwiftData cache)
```

### Stack at a glance
* **Agent runtime:** LangGraph + MCP Python SDK; one container per agent for horizontal scaling.
* **MCP servers:** FastMCP, one container per topic; deterministic Python, easy to unit-test.
* **API layer:** FastAPI + Uvicorn (HTTP/2).
* **Storage:** Postgres 16 with `pgvector` (embeddings + cards), Redis (rate limiting + agent task locks), S3 (generated/cached images).
* **Observability:** OpenTelemetry traces per agent run; every `master_event_id` is traceable from source URL → published card.
* **Sources (today):** CBC, CTV, Global, The Globe and Mail, National Post, Toronto Star, La Presse, CP24, Narcity, IRCC news room, LEGISinfo, Open Parliament, CREA, CMHC, OEM press wires, CNW.

### LLM System Prompt
```text
You are an expert, completely objective Canadian journalist.
Your task is to rewrite the provided raw news article into a micro-summary card.

Strict Formatting Rules:
1. Headline: Maximum 12 words. Factual, informative, no clickbait.
2. Body: Exactly 55 to 65 words. One cohesive paragraph.
3. Tone: Neutral, journalistic, third-person.
4. Compliance: Do not copy any consecutive 4-word sequence from the source.
5. Content Focus: Prioritize Who, What, When, Where, Why.
6. For immigration stories, always cite the source program (Express Entry,
   CEC, FSW, PNP-stream-name) and the specific draw/round number if present.
```

### Database Schema (PostgreSQL)
```sql
CREATE TABLE news_sources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    base_url VARCHAR(255) NOT NULL,
    logo_url VARCHAR(255),
    reliability_rating INT DEFAULT 5
);

CREATE TABLE news_cards (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id INT REFERENCES news_sources(id),
    master_event_id UUID,                    -- groups duplicates
    original_url TEXT UNIQUE NOT NULL,
    url_hash CHAR(64) UNIQUE NOT NULL,
    title_slug VARCHAR(255) NOT NULL,
    headline VARCHAR(150) NOT NULL,
    summary_body TEXT NOT NULL,
    image_url TEXT,
    category VARCHAR(50) NOT NULL,           -- 'Immigration', 'Politics', 'Local', etc.
    geo_scope VARCHAR(50) DEFAULT 'National',
    city_tag VARCHAR(100),
    status VARCHAR(20) DEFAULT 'draft',      -- draft | pending | published | rejected
    embedding VECTOR(384),                   -- pgvector for similarity dedup
    published_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_cards_feed ON news_cards (status, published_at DESC, id DESC);
CREATE INDEX idx_cards_city ON news_cards (city_tag, status, published_at DESC);
CREATE INDEX idx_cards_category ON news_cards (category, status, published_at DESC);

CREATE TABLE editor_audit_log (
    id BIGSERIAL PRIMARY KEY,
    card_id UUID REFERENCES news_cards(id),
    editor_id INT NOT NULL,
    action VARCHAR(20) NOT NULL,             -- approved | rejected | edited
    gate_checks_json JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

---

## 8. Human-In-The-Loop (HITL) Operations

Lightweight Next.js admin dashboard. Split-screen: original article (left), AI draft + 8-gate checklist (right). One-click approve once all gates green. Single editor can clear ~150 cards/day.

---

## 9. Implementation Roadmap (16 weeks)

| Phase | Weeks | Focus | Deliverables |
|-------|-------|-------|--------------|
| 1. Foundation | 1–3 | Legal setup, brand, first 3 MCP servers (news-rss, ircc, extractor) | MCP servers callable from a notebook |
| 2. Agent Graph | 4–7 | LangGraph wiring of A1–A8, Postgres + pgvector, deterministic guards | End-to-end run producing draft cards into staging |
| 3. HITL Dashboard | 8–9 | Editor portal + 8-gate checklist + audit log | Editors publishing live; tone classifier trained on first 1K rejections |
| 4. iOS Native | 10–13 | SwiftUI feed, gestures, offline cache, `/api/v1/cards` | TestFlight alpha |
| 5. Beta & Launch | 14–16 | 100-user beta, remaining MCP servers (housing, automotive, parliament), App Store review | Production launch with 5 verticals |

---

## 10. Monetization Strategy

1. **Native Sponsored Cards** — every 15–20 swipes; identical layout with subtle "Sponsored" label.
2. **Premium Audio Briefings** — $2.99/month; ElevenLabs TTS stitches a personalized commute audio feed.
3. **Hyper-local B2B placements** — small businesses target users filtering by their municipality.
4. **Immigration Pro tier** — $4.99/month: real-time draw notifications, CRS calculator, document checklist tied to news events.
