"""Shared Pydantic contracts that flow between agents.

Every inter-agent message validates against these models. A malformed payload
halts the run and pages ops rather than silently producing bad cards.
"""

from datetime import datetime
from enum import Enum
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, HttpUrl


class Topic(str, Enum):
    general = "general"
    immigration = "immigration"
    politics = "politics"
    housing = "housing"
    automotive = "automotive"


class GeoScope(str, Enum):
    national = "National"
    provincial = "Provincial"
    municipal = "Municipal"


class IngestionPlan(BaseModel):
    run_id: UUID = Field(default_factory=uuid4)
    sources: list[int]
    topics: list[Topic]
    max_articles_per_source: int = 20


class RawArticle(BaseModel):
    source_id: int
    topic: Topic
    url: HttpUrl
    url_hash: str = Field(min_length=64, max_length=64)
    title: str
    body_text: str = Field(min_length=200)
    published_at: datetime
    author: str | None = None
    image_url: HttpUrl | None = None


class ClusteredArticle(BaseModel):
    master_event_id: UUID = Field(default_factory=uuid4)
    primary: RawArticle
    duplicates: list[RawArticle] = Field(default_factory=list)
    similarity_scores: dict[str, float] = Field(default_factory=dict)


class EnrichedArticle(BaseModel):
    cluster: ClusteredArticle
    final_image_url: HttpUrl | None = None
    image_provenance: Literal["og", "generated", "none"] = "none"


class DraftCard(BaseModel):
    master_event_id: UUID
    headline: str = Field(max_length=150)
    body: str
    word_count: int
    topic: Topic
    geo_scope: GeoScope = GeoScope.national
    city_tag: str | None = None
    source_ref: RawArticle
    image_url: HttpUrl | None = None
    llm_model: str
    llm_trace_id: str = ""


class GuardVerdict(BaseModel):
    passed: bool
    gate_results: dict[str, bool] = Field(default_factory=dict)
    failures: list[str] = Field(default_factory=list)
    reviewer: Literal["fact_check", "compliance", "tone"]
    notes: str | None = None
