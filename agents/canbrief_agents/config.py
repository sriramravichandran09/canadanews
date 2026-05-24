from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    # --- LLM provider switch ---
    llm_provider: Literal["gemini", "groq", "anthropic"] = Field(default="gemini")

    # Anthropic (used when llm_provider="anthropic")
    anthropic_api_key: str = Field(default="")
    summarizer_model: str = Field(default="claude-sonnet-4-6")
    factcheck_model: str = Field(default="claude-sonnet-4-6")
    routine_model: str = Field(default="claude-haiku-4-5-20251001")

    # Google Gemini (used when llm_provider="gemini")
    google_api_key: str = Field(default="")
    gemini_summarizer_model: str = Field(default="gemini-2.0-flash")
    gemini_factcheck_model: str = Field(default="gemini-2.0-flash")
    gemini_routine_model: str = Field(default="gemini-2.0-flash-lite")

    # Groq (used when llm_provider="groq")
    groq_api_key: str = Field(default="")
    groq_summarizer_model: str = Field(default="llama-3.3-70b-versatile")
    groq_factcheck_model: str = Field(default="llama-3.3-70b-versatile")
    groq_routine_model: str = Field(default="llama-3.1-8b-instant")

    # --- Infra ---
    database_url: str = Field(default="postgresql+asyncpg://canbrief:canbrief_dev@localhost:5432/canbrief")

    mcp_transport: str = Field(default="stdio")
    mcp_news_rss_url: str = Field(default="http://localhost:7001")
    mcp_ircc_url: str = Field(default="http://localhost:7002")
    mcp_parliament_url: str = Field(default="http://localhost:7003")
    mcp_housing_url: str = Field(default="http://localhost:7004")
    mcp_automotive_url: str = Field(default="http://localhost:7005")
    mcp_extractor_url: str = Field(default="http://localhost:7006")
    mcp_image_url: str = Field(default="http://localhost:7007")


@lru_cache
def get_settings() -> AgentSettings:
    return AgentSettings()
