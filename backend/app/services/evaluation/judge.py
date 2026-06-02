from __future__ import annotations

from app.prompts.loader import load_prompt_schema
from app.providers.llm import get_llm_provider
from app.providers.llm.retry import generate_with_retry
from app.schemas.evaluation import EvaluationRequest, LLMJudgeResult


class LLMJudgeService:
    def __init__(self) -> None:
        self.provider = get_llm_provider()

    def judge(self, request: EvaluationRequest) -> LLMJudgeResult:
        response = generate_with_retry(
            self.provider,
            prompt_name="llm_judge",
            prompt_version="v1",
            schema=load_prompt_schema("llm_judge"),
            system_prompt="Score the item strictly against the rubric. Return evidence and calibrated confidence.",
            user_payload=request.model_dump(),
            model=request.model,
        )
        return LLMJudgeResult.model_validate(response.content)
