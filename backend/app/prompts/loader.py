from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PROMPTS_ROOT = Path(__file__).resolve().parents[3] / "prompts"


@lru_cache(maxsize=32)
def load_prompt_template(prompt_name: str, version: str) -> str:
    return (PROMPTS_ROOT / prompt_name / f"{version}.md").read_text(encoding="utf-8")


@lru_cache(maxsize=32)
def load_prompt_schema(prompt_name: str) -> dict:
    return json.loads((PROMPTS_ROOT / prompt_name / "schema.json").read_text(encoding="utf-8"))
