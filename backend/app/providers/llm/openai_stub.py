from __future__ import annotations

from app.providers.llm.base import LLMProvider, LLMResponse, LLMUsage


class OpenAIStubProvider(LLMProvider):
    provider_name = "openai_stub"

    def generate_structured(self, **_: object) -> LLMResponse:
        raise NotImplementedError("OpenAI provider is intentionally stubbed for future implementation.")
