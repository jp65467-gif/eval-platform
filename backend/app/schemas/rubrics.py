from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class RubricCriterionDraft(BaseModel):
    name: str
    definition: str
    objective: bool
    scale: Literal["binary", "ordinal_1_5", "pairwise_preference"]
    anchors: list[str] = Field(default_factory=list)
    positive_example: str
    negative_example: str
    default_presentation_mode: Literal["pre_fill", "commit_first", "blind"]


class RubricDraft(BaseModel):
    rubric_name: str
    criteria: list[RubricCriterionDraft]


class GuidelineDraft(BaseModel):
    markdown: str
    dos: list[str] = Field(default_factory=list)
    donts: list[str] = Field(default_factory=list)
    pitfalls: list[str] = Field(default_factory=list)
    calibration_examples: list[dict[str, Any]] = Field(default_factory=list)


class RubricGenerationRequest(BaseModel):
    task_description: str
    dataset_field_summary: dict[str, Any] = Field(default_factory=dict)
    sample_items: list[dict[str, Any]] = Field(default_factory=list)
    model: str = "claude-opus-4-7"


class RubricGenerationResponse(BaseModel):
    rubric: RubricDraft
    guideline: GuidelineDraft
