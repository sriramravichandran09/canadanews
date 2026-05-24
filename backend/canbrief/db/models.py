from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class NewsSource(Base):
    __tablename__ = "news_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    base_url: Mapped[str] = mapped_column(String(255))
    logo_url: Mapped[str | None] = mapped_column(String(255))
    topic: Mapped[str] = mapped_column(String(50), default="general")
    reliability_rating: Mapped[int] = mapped_column(default=5)
    status: Mapped[str] = mapped_column(String(20), default="active")
    last_crawled_at: Mapped[datetime | None]


class NewsCard(Base):
    __tablename__ = "news_cards"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("news_sources.id"))
    master_event_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    original_url: Mapped[str] = mapped_column(Text, unique=True)
    url_hash: Mapped[str] = mapped_column(String(64), unique=True)
    title_slug: Mapped[str] = mapped_column(String(255))
    headline: Mapped[str] = mapped_column(String(150))
    summary_body: Mapped[str] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(50))
    geo_scope: Mapped[str] = mapped_column(String(50), default="National")
    city_tag: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default="draft")
    llm_model: Mapped[str | None] = mapped_column(String(100))
    llm_trace_id: Mapped[str | None] = mapped_column(String(100))
    published_at: Mapped[datetime]
    created_at: Mapped[datetime]

    source: Mapped["NewsSource"] = relationship(lazy="joined")


class EditorAuditLog(Base):
    __tablename__ = "editor_audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("news_cards.id"))
    editor_id: Mapped[int]
    action: Mapped[str] = mapped_column(String(20))
    gate_checks_json: Mapped[dict] = mapped_column(JSONB)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime]
