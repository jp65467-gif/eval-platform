from __future__ import annotations

from app.core.config import get_settings
from app.providers.llm.anthropic import AnthropicProvider
from app.providers.llm.base import LLMProvider
from app.providers.llm.mock import MockLLMProvider


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.offline_mode:
        return MockLLMProvider()
    return AnthropicProvider()
