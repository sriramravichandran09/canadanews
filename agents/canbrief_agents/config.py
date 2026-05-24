from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    anthropic_api_key: str = Field(default="")
    summarizer_model: str = Field(default="claude-sonnet-4-6")
    factcheck_model: str = Field(default="claude-sonnet-4-6")
    routine_model: str = Field(default="claude-haiku-4-5-20251001")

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
