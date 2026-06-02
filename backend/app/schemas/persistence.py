from __future__ import annotations

from pydantic import BaseModel, Field


class PersistedDatasetSummary(BaseModel):
    id: str
    name: str
    version: int
    itemCount: int
    sourceFormat: str
    sampling: str = "configured"
    status: str = "Ready"


class PersistedRunSummary(BaseModel):
    id: str
    name: str
    status: str
    itemCount: int = 0
    llmJudgements: int = 0
    humanRoutedItems: int = 0


class BootstrapResponse(BaseModel):
    organization_id: str
    workspace_id: str
    project_id: str
    routing_policy_id: str
    dataset_version_id: str
    rubric_version_id: str
    evaluation_run_id: str


class PersistJudgementRequest(BaseModel):
    evaluation_run_item_id: str
    criterion_id_map: dict[str, str] = Field(default_factory=dict)
    provider: str = "mock"
    model: str = "claude-haiku-4-5"
    prompt_name: str = "llm_judge"
    prompt_version: str = "v1"
