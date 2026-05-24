"""Factory that returns the right LLMClient based on env config."""

from functools import lru_cache

from canbrief_agents.config import AgentSettings, get_settings
from canbrief_agents.llm.base import LLMClient


@lru_cache
def get_client() -> LLMClient:
    s = get_settings()
    provider = s.llm_provider.lower()

    if provider == "gemini":
        from canbrief_agents.llm.gemini_client import GeminiClient
        return GeminiClient(api_key=s.google_api_key)

    if provider == "groq":
        from canbrief_agents.llm.groq_client import GroqClient
        return GroqClient(api_key=s.groq_api_key)

    if provider == "anthropic":
        from canbrief_agents.llm.anthropic_client import AnthropicClient
        return AnthropicClient(api_key=s.anthropic_api_key)

    raise RuntimeError(
        f"Unknown LLM_PROVIDER={s.llm_provider!r}. Use 'gemini', 'groq', or 'anthropic'."
    )


def get_summarizer_model(s: AgentSettings | None = None) -> str:
    s = s or get_settings()
    return {
        "gemini": s.gemini_summarizer_model,
        "groq": s.groq_summarizer_model,
        "anthropic": s.summarizer_model,
    }[s.llm_provider.lower()]


def get_factcheck_model(s: AgentSettings | None = None) -> str:
    s = s or get_settings()
    return {
        "gemini": s.gemini_factcheck_model,
        "groq": s.groq_factcheck_model,
        "anthropic": s.factcheck_model,
    }[s.llm_provider.lower()]
