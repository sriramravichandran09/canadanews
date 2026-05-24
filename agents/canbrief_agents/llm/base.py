"""Provider-agnostic LLM interface.

Every agent that needs an LLM depends on this Protocol, never on a concrete
SDK. Swapping Gemini -> Anthropic -> Groq -> Ollama is a one-line .env change
(LLM_PROVIDER=...), not a code change.
"""

from typing import Protocol

from pydantic import BaseModel


class LLMResponse(BaseModel):
    text: str
    model: str
    trace_id: str = ""


class LLMClient(Protocol):
    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        model: str,
        max_tokens: int = 800,
    ) -> LLMResponse:
        """Return a response whose `text` is a JSON object string.

        Implementations should set provider-side JSON mode where available
        (Gemini `response_mime_type`, Anthropic strict prompt) so the caller
        can json.loads() the result without retries.
        """
        ...
