"""Gemini implementation of LLMClient. Uses the free-tier Gemini Flash."""

from google import genai
from google.genai import types

from canbrief_agents.llm.base import LLMResponse


class GeminiClient:
    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise RuntimeError("GOOGLE_API_KEY is required for Gemini provider")
        self._client = genai.Client(api_key=api_key)

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        model: str,
        max_tokens: int = 800,
    ) -> LLMResponse:
        resp = await self._client.aio.models.generate_content(
            model=model,
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                max_output_tokens=max_tokens,
                temperature=0.2,
            ),
        )
        return LLMResponse(
            text=resp.text or "{}",
            model=model,
            trace_id=getattr(resp, "response_id", "") or "",
        )
