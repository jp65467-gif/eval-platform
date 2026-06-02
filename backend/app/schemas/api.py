from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DatasetCreateRequest(BaseModel):
    project_id: str
    name: str
    description: str | None = None
    source_format: str
    schema_mapping: dict[str, Any] = Field(default_factory=dict)
    items: list[dict[str, Any]] = Field(default_factory=list)


class RubricCreateRequest(BaseModel):
    project_id: str
    name: str
    description: str | None = None
    task_description: str
    annotation_schema: dict[str, Any] = Field(default_factory=dict)
    criteria: list[dict[str, Any]] = Field(default_factory=list)
    guideline: dict[str, Any] = Field(default_factory=dict)


class EvaluationRunCreateRequest(BaseModel):
    project_id: str
    dataset_version_id: str
    rubric_version_id: str
    routing_policy_id: str | None = None
    name: str
    sample_item_ids: list[str] = Field(default_factory=list)


class AnnotationTaskResponse(BaseModel):
    task_token: str
    item: dict[str, Any]
    criteria: list[dict[str, Any]]
    guideline: dict[str, Any]


class AnnotationSubmissionRequest(BaseModel):
    task_token: str
    criteria: list[dict[str, Any]] = Field(default_factory=list)
