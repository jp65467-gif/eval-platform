from __future__ import annotations

from app.core.config import get_settings
from app.providers.human_eval.base import HumanEvalProvider
from app.providers.human_eval.mock import MockHumanEvalProvider
from app.providers.human_eval.mturk import MTurkProvider
from app.providers.human_eval.prolific import ProlificProvider


def get_human_eval_provider(display_tier: str) -> HumanEvalProvider:
    settings = get_settings()
    if settings.offline_mode:
        return MockHumanEvalProvider()
    if display_tier == "premium":
        return ProlificProvider()
    if display_tier == "standard":
        return MTurkProvider()
    return MockHumanEvalProvider()
