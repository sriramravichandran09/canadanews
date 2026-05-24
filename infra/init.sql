-- CanBrief Postgres schema. Idempotent: re-applies cleanly.
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS news_sources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    base_url VARCHAR(255) NOT NULL,
    logo_url VARCHAR(255),
    topic VARCHAR(50) NOT NULL DEFAULT 'general',
    reliability_rating INT DEFAULT 5 CHECK (reliability_rating BETWEEN 1 AND 10),
    status VARCHAR(20) NOT NULL DEFAULT 'active',  -- active | degraded | dead
    last_crawled_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS news_cards (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id INT REFERENCES news_sources(id),
    master_event_id UUID,
    original_url TEXT UNIQUE NOT NULL,
    url_hash CHAR(64) UNIQUE NOT NULL,
    title_slug VARCHAR(255) NOT NULL,
    headline VARCHAR(150) NOT NULL,
    summary_body TEXT NOT NULL,
    image_url TEXT,
    category VARCHAR(50) NOT NULL,
    geo_scope VARCHAR(50) NOT NULL DEFAULT 'National',
    city_tag VARCHAR(100),
    status VARCHAR(20) NOT NULL DEFAULT 'draft',  -- draft | pending | published | rejected
    embedding vector(384),
    llm_model VARCHAR(100),
    llm_trace_id VARCHAR(100),
    published_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_cards_feed
  ON news_cards (status, published_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_cards_city
  ON news_cards (city_tag, status, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_cards_category
  ON news_cards (category, status, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_cards_master
  ON news_cards (master_event_id);
CREATE INDEX IF NOT EXISTS idx_cards_embedding
  ON news_cards USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS editor_audit_log (
    id BIGSERIAL PRIMARY KEY,
    card_id UUID REFERENCES news_cards(id),
    editor_id INT NOT NULL,
    action VARCHAR(20) NOT NULL,
    gate_checks_json JSONB NOT NULL,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agent_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL DEFAULT 'running',  -- running | succeeded | failed
    plan_json JSONB,
    error TEXT
);

CREATE TABLE IF NOT EXISTS agent_events (
    id BIGSERIAL PRIMARY KEY,
    run_id UUID REFERENCES agent_runs(id) ON DELETE CASCADE,
    agent VARCHAR(50) NOT NULL,
    event VARCHAR(50) NOT NULL,
    payload JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_events_run ON agent_events (run_id, created_at);
