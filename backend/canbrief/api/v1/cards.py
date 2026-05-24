import base64
import json
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from canbrief.db.models import NewsCard
from canbrief.db.session import get_session

router = APIRouter(prefix="/api/v1", tags=["cards"])


class GeoScope(str, Enum):
    national = "National"
    provincial = "Provincial"
    municipal = "Municipal"


class SourceOut(BaseModel):
    name: str
    logo_url: HttpUrl | None = None
    reliability_rating: int


class CardOut(BaseModel):
    id: UUID
    headline: str = Field(max_length=150)
    summary_body: str
    image_url: HttpUrl | None = None
    category: str
    geo_scope: GeoScope
    city_tag: str | None = None
    published_at: datetime
    original_url: HttpUrl
    source: SourceOut


class CardPage(BaseModel):
    items: list[CardOut]
    next_cursor: str | None
    cached_until: datetime


class FeedFilters(BaseModel):
    city: str | None = Field(default=None, max_length=100)
    province: str | None = Field(default=None, max_length=50)
    category: str | None = Field(default=None, max_length=50)
    limit: int = Field(default=20, ge=1, le=50)
    cursor: str | None = None


def _decode_cursor(cursor: str | None) -> tuple[datetime, UUID] | None:
    if not cursor:
        return None
    raw = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    return datetime.fromisoformat(raw["p"]), UUID(raw["i"])


def _encode_cursor(card: NewsCard) -> str:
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
        select(NewsCard)
        .where(NewsCard.status == "published")
        .order_by(NewsCard.published_at.desc(), NewsCard.id.desc())
        .limit(filters.limit + 1)
    )

    if filters.category:
        stmt = stmt.where(NewsCard.category == filters.category)
    if filters.city:
        stmt = stmt.where(NewsCard.city_tag == filters.city)
    elif filters.province:
        stmt = stmt.where(NewsCard.geo_scope.in_([GeoScope.provincial.value, GeoScope.national.value]))

    if (decoded := _decode_cursor(filters.cursor)) is not None:
        cut_ts, cut_id = decoded
        stmt = stmt.where(
            (NewsCard.published_at < cut_ts)
            | ((NewsCard.published_at == cut_ts) & (NewsCard.id < cut_id))
        )

    result = await session.execute(stmt)
    cards = list(result.scalars().all())
    has_more = len(cards) > filters.limit
    cards = cards[: filters.limit]

    items = [
        CardOut(
            id=c.id,
            headline=c.headline,
            summary_body=c.summary_body,
            image_url=c.image_url,
            category=c.category,
            geo_scope=GeoScope(c.geo_scope),
            city_tag=c.city_tag,
            published_at=c.published_at,
            original_url=c.original_url,
            source=SourceOut(
                name=c.source.name,
                logo_url=c.source.logo_url,
                reliability_rating=c.source.reliability_rating,
            ),
        )
        for c in cards
    ]

    return CardPage(
        items=items,
        next_cursor=_encode_cursor(cards[-1]) if has_more and cards else None,
        cached_until=datetime.now(timezone.utc) + timedelta(minutes=2),
    )
