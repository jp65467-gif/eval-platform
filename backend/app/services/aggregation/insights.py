from __future__ import annotations

from app.prompts.loader import load_prompt_schema
from app.providers.llm import get_llm_provider


class InsightService:
    def __init__(self) -> None:
        self.provider = get_llm_provider()

    def summarize(self, payload: dict, model: str = "claude-opus-4-7") -> str:
        response = self.provider.generate_structured(
            prompt_name="insight_summarizer",
            prompt_version="v1",
            schema=load_prompt_schema("insight_summarizer"),
            system_prompt="Write a concise executive summary of the evaluation findings.",
            user_payload=payload,
            model=model,
        )
        report = response.content.get("report", "")
        return str(report)
