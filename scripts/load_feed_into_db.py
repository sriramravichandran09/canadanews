"""Take the JSON cards from scripts/preview/feed.json and INSERT them into
news_cards with status='published' so the FastAPI endpoint can serve them.

Run after `make up && make migrate && make seed`.

  python scripts/load_feed_into_db.py
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from canbrief.core.config import get_settings


async def main() -> int:
    feed_path = ROOT / "scripts" / "preview" / "feed.json"
    if not feed_path.exists():
        print(f"ERROR: {feed_path} not found. Run scripts/build_demo_feed.py first.")
        return 1

    cards = json.loads(feed_path.read_text())["cards"]
    if not cards:
        print("No cards to load.")
        return 1

    settings = get_settings()
    engine = create_async_engine(settings.database_url, echo=False)
    SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

    async with SessionLocal() as s:
        # Resolve source_id by name (assumes infra/seed.sql ran)
        src_lookup = {}
        for row in (await s.execute(text("SELECT id, name FROM news_sources"))).all():
            src_lookup[row.name] = row.id

        if not src_lookup:
            print("ERROR: news_sources is empty. Run `make seed` first.")
            return 1

        inserted = 0
        for c in cards:
            source_id = src_lookup.get(c["source_name"])
            if not source_id:
                print(f"  ! skip {c['source_name']}: not in news_sources")
                continue

            url = c["original_url"]
            url_hash = hashlib.sha256(url.encode()).hexdigest()

            # Upsert by url
            await s.execute(text("""
                INSERT INTO news_cards
                    (id, source_id, original_url, url_hash, title_slug, headline,
                     summary_body, image_url, category, geo_scope, city_tag,
                     status, llm_model, published_at, created_at)
                VALUES
                    (:id, :source_id, :url, :url_hash, :slug, :headline,
                     :body, :image, :category, 'National', NULL,
                     'published', 'llama-3.3-70b-versatile', :pub, NOW())
                ON CONFLICT (original_url) DO UPDATE SET
                    headline = EXCLUDED.headline,
                    summary_body = EXCLUDED.summary_body,
                    image_url = EXCLUDED.image_url,
                    status = 'published'
            """), {
                "id": str(uuid4()),
                "source_id": source_id,
                "url": url,
                "url_hash": url_hash,
                "slug": c["headline"][:200],
                "headline": c["headline"],
                "body": c["body"],
                "image": c.get("image_url"),
                "category": c.get("topic", "general").capitalize(),
                "pub": datetime.fromisoformat(c["published_at"].replace("Z", "+00:00")),
            })
            inserted += 1

        await s.commit()
        print(f"Loaded {inserted} cards into news_cards (status='published')")
        print("Test:  curl http://localhost:8000/api/v1/cards | jq")

    await engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
