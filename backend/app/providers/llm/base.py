from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(slots=True)
class LLMUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0


@dataclass(slots=True)
class LLMResponse:
    provider: str
    model: str
    prompt_name: str
    prompt_version: str
    content: dict[str, Any]
    raw_response: dict[str, Any]
    usage: LLMUsage
    latency_ms: int


class LLMProvider(Protocol):
    provider_name: str

    def generate_structured(
        self,
        *,
        prompt_name: str,
        prompt_version: str,
        schema: dict[str, Any],
        system_prompt: str,
        user_payload: dict[str, Any],
        model: str,
    ) -> LLMResponse: ...
