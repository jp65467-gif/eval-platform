from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class EvaluationCriterionResult(BaseModel):
    criterion_name: str
    score: Any
    evidence: str
    confidence: float
    failed: bool


class LLMJudgeResult(BaseModel):
    criteria: list[EvaluationCriterionResult]
    overall_confidence: float
    summary: str


class EvaluationRequest(BaseModel):
    item: dict[str, Any]
    rubric: dict[str, Any]
    model: str = "claude-haiku-4-5"


class RoutingDecision(BaseModel):
    route_to_human: bool
    human_review_tier: str
    routing_reasons: list[str] = Field(default_factory=list)
    criterion_modes: dict[str, str] = Field(default_factory=dict)
