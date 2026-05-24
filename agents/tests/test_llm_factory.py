import os
from unittest.mock import patch

import pytest

from canbrief_agents import config
from canbrief_agents.llm import factory


def _reset_caches() -> None:
    config.get_settings.cache_clear()
    factory.get_client.cache_clear()


def test_summarizer_model_resolves_per_provider():
    _reset_caches()
    with patch.dict(os.environ, {"LLM_PROVIDER": "gemini", "GOOGLE_API_KEY": "x"}, clear=False):
        assert factory.get_summarizer_model().startswith("gemini-")
    _reset_caches()
    with patch.dict(os.environ, {"LLM_PROVIDER": "anthropic", "ANTHROPIC_API_KEY": "x"}, clear=False):
        assert factory.get_summarizer_model().startswith("claude-")
    _reset_caches()


def test_unknown_provider_raises():
    _reset_caches()
    with patch.dict(os.environ, {"LLM_PROVIDER": "ollama"}, clear=False):
        # pydantic Literal validation rejects unknown providers at settings load
        with pytest.raises(Exception):
            config.get_settings()
    _reset_caches()
