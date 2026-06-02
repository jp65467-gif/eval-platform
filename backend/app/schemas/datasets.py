from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DatasetItemPayload(BaseModel):
    input: str
    output: str
    reference: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    trace: dict[str, Any] | None = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


class DatasetSummary(BaseModel):
    id: str
    name: str
    version: int
    item_count: int
    source_format: str
