from __future__ import annotations

import json
import time
from typing import Any

import anthropic
from anthropic import Anthropic
from anthropic.types.message import Message

from app.core.config import get_settings
from app.prompts.loader import load_prompt_template
from app.providers.llm.base import LLMProvider, LLMResponse, LLMUsage


class AnthropicProvider(LLMProvider):
    provider_name = "anthropic"

    def __init__(self) -> None:
        settings = get_settings()
        self._client = Anthropic(api_key=settings.anthropic_api_key) if settings.anthropic_api_key else Anthropic()

    def generate_structured(
        self,
        *,
        prompt_name: str,
        prompt_version: str,
        schema: dict[str, Any],
        system_prompt: str,
        user_payload: dict[str, Any],
        model: str,
    ) -> LLMResponse:
        rendered_system = f"{load_prompt_template(prompt_name, prompt_version)}\n\n{system_prompt}".strip()
        started = time.perf_counter()
        try:
            response = self._client.messages.create(
                model=model,
                max_tokens=16000,
                system=rendered_system,
                messages=[{"role": "user", "content": json.dumps(user_payload, sort_keys=True)}],
                cache_control={"type": "ephemeral"},
                thinking={"type": "adaptive"},
                output_config={"effort": "high", "format": {"type": "json_schema", "schema": schema}},
            )
        except anthropic.APIError:
            raise
        latency_ms = int((time.perf_counter() - started) * 1000)
        parsed = _parse_response(response)
        usage = LLMUsage(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            cache_read_input_tokens=getattr(response.usage, "cache_read_input_tokens", 0) or 0,
            cache_creation_input_tokens=getattr(response.usage, "cache_creation_input_tokens", 0) or 0,
        )
        return LLMResponse(
            provider=self.provider_name,
            model=model,
            prompt_name=prompt_name,
            prompt_version=prompt_version,
            content=parsed,
            raw_response=response.model_dump(mode="json"),
            usage=usage,
            latency_ms=latency_ms,
        )


def _parse_response(response: Message) -> dict[str, Any]:
    text = "".join(block.text for block in response.content if block.type == "text")
    return json.loads(text)
