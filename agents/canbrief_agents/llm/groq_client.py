"""Groq implementation of LLMClient.

Groq's free tier: 30 RPM, no daily token cap on Llama 3.3 70B. Sub-second latency.
API is OpenAI-compatible with native JSON mode via response_format.

Important: Groq's JSON mode requires the word "JSON" to appear in the prompt.
Our summarizer/fact_check system prompts already say "Output JSON: ..." so we're safe.
"""

from groq import AsyncGroq

from canbrief_agents.llm.base import LLMResponse


class GroqClient:
    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is required for Groq provider")
        self._client = AsyncGroq(api_key=api_key)

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        model: str,
        max_tokens: int = 800,
    ) -> LLMResponse:
        resp = await self._client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return LLMResponse(
            text=resp.choices[0].message.content or "{}",
            model=model,
            trace_id=resp.id,
        )
