"""LLM provider with retry + exponential backoff wrapper."""
from __future__ import annotations

import time
from typing import Any

from app.providers.llm.base import LLMProvider, LLMResponse


def generate_with_retry(
    provider: LLMProvider,
    *,
    prompt_name: str,
    prompt_version: str,
    schema: dict[str, Any],
    system_prompt: str,
    user_payload: dict[str, Any],
    model: str,
    max_retries: int = 3,
    base_delay: float = 1.0,
) -> LLMResponse:
    """Retry wrapper with exponential backoff for transient API errors."""
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            return provider.generate_structured(
                prompt_name=prompt_name,
                prompt_version=prompt_version,
                schema=schema,
                system_prompt=system_prompt,
                user_payload=user_payload,
                model=model,
            )
        except Exception as exc:
            last_exc = exc
            # Don't retry on validation errors or auth failures
            msg = str(exc).lower()
            if any(k in msg for k in ("invalid_api_key", "authentication", "permission", "not_found")):
                raise
            if attempt < max_retries - 1:
                time.sleep(base_delay * (2 ** attempt))
    raise RuntimeError(f"LLM call failed after {max_retries} attempts") from last_exc
