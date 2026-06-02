from __future__ import annotations

from app.prompts.loader import load_prompt_schema
from app.providers.llm import get_llm_provider
from app.providers.llm.retry import generate_with_retry
from app.schemas.rubrics import GuidelineDraft, RubricDraft, RubricGenerationRequest, RubricGenerationResponse


class RubricGenerationService:
    def __init__(self) -> None:
        self.provider = get_llm_provider()

    def generate(self, request: RubricGenerationRequest) -> RubricGenerationResponse:
        rubric_response = generate_with_retry(
            self.provider,
            prompt_name="rubric_generator",
            prompt_version="v1",
            schema=load_prompt_schema("rubric_generator"),
            system_prompt="Classify criteria as objective when they are verifiable against explicit evidence. Favor commit_first or blind for subjective criteria.",
            user_payload=request.model_dump(),
            model=request.model,
        )
        guideline_response = generate_with_retry(
            self.provider,
            prompt_name="guideline_generator",
            prompt_version="v1",
            schema=load_prompt_schema("guideline_generator"),
            system_prompt="Produce concise but specific human-annotator guidelines that warn against automation bias.",
            user_payload=request.model_dump(),
            model=request.model,
        )
        return RubricGenerationResponse(
            rubric=RubricDraft.model_validate(rubric_response.content),
            guideline=GuidelineDraft.model_validate(guideline_response.content),
        )
