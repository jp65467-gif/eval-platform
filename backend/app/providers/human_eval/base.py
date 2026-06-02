from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(slots=True)
class HumanTaskRequest:
    run_id: str
    item_ids: list[str]
    tier: str
    config: dict[str, Any]


@dataclass(slots=True)
class HumanTaskResult:
    provider_type: str
    external_task_id: str
    status: str
    submissions: list[dict[str, Any]]


class HumanEvalProvider(Protocol):
    provider_type: str
    display_tier: str

    def create_task_batch(self, request: HumanTaskRequest) -> HumanTaskResult: ...
    def get_task_batch_status(self, external_task_id: str) -> HumanTaskResult: ...
    def list_submissions(self, external_task_id: str) -> list[dict[str, Any]]: ...
    def cancel_task_batch(self, external_task_id: str) -> None: ...
    def validate_webhook(self, payload: bytes, signature: str | None) -> bool: ...
