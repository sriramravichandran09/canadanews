"""Anthropic implementation of LLMClient."""

from anthropic import AsyncAnthropic

from canbrief_agents.llm.base import LLMResponse


class AnthropicClient:
    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is required for Anthropic provider")
        self._client = AsyncAnthropic(api_key=api_key)

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        model: str,
        max_tokens: int = 800,
    ) -> LLMResponse:
        # Anthropic has no native JSON mode; we rely on a strict prompt
        # plus prefilling the assistant turn with '{' to force JSON start.
        msg = await self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system + "\n\nReturn ONLY valid JSON. No prose, no markdown fences.",
            messages=[
                {"role": "user", "content": user},
                {"role": "assistant", "content": "{"},
            ],
        )
        text = "{" + msg.content[0].text
        return LLMResponse(text=text, model=model, trace_id=msg.id)
