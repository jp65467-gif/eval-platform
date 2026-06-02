"""Prolific API integration behind ENABLE_PROLIFIC feature flag."""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

import httpx

from app.core.config import get_settings
from app.providers.human_eval.base import HumanEvalProvider, HumanTaskRequest, HumanTaskResult

PROLIFIC_API_BASE = "https://api.prolific.com/api/v1"


class ProlificProvider(HumanEvalProvider):
    provider_type = "prolific"
    display_tier = "premium"

    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.prolific_api_key or "PROLIFIC_API_KEY_PLACEHOLDER"
        self._webhook_secret = settings.prolific_webhook_secret or ""
        self._annotation_base_url = settings.nextauth_url
        self._client = httpx.Client(
            base_url=PROLIFIC_API_BASE,
            headers={"Authorization": f"Token {self._api_key}", "Content-Type": "application/json"},
            timeout=30.0,
        )

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def create_task_batch(self, request: HumanTaskRequest) -> HumanTaskResult:
        study_url = f"{self._annotation_base_url}/annotate/{{%PROLIFIC_PID%}}?run={request.run_id}"
        n_items = len(request.item_ids)
        reward_cents = request.config.get("reward_cents", 150)  # £1.50 default
        max_submissions = request.config.get("annotations_per_item", 3)

        payload = {
            "name": f"Eval run {request.run_id[:8]}",
            "internal_name": f"eval-{request.run_id}",
            "description": request.config.get("description", "Annotation task for AI evaluation platform."),
            "external_study_url": study_url,
            "prolific_id_option": "url_parameters",
            "completion_option": "url",
            "completion_codes": [
                {"code": "EVAL_DONE", "code_type": "COMPLETED", "actions": [{"action": "AUTOMATICALLY_APPROVE"}]}
            ],
            "total_available_places": max_submissions * n_items,
            "estimated_completion_time": request.config.get("estimated_minutes", 10),
            "reward": reward_cents,
            "device_compatibility": ["desktop"],
            "peripheral_requirements": [],
            "filters": request.config.get("filters", []),
        }

        resp = self._client.post("/studies/", content=json.dumps(payload))
        resp.raise_for_status()
        study = resp.json()
        study_id = study["id"]

        # Publish immediately if configured
        if request.config.get("auto_publish", False):
            pub = self._client.post(f"/studies/{study_id}/transition/", content=json.dumps({"action": "PUBLISH"}))
            pub.raise_for_status()

        return HumanTaskResult(
            provider_type=self.provider_type,
            external_task_id=study_id,
            status="pending",
            submissions=[],
        )

    def get_task_batch_status(self, external_task_id: str) -> HumanTaskResult:
        resp = self._client.get(f"/studies/{external_task_id}/")
        resp.raise_for_status()
        study = resp.json()
        status_map = {
            "UNPUBLISHED": "pending",
            "ACTIVE": "active",
            "PAUSED": "paused",
            "AWAITING REVIEW": "awaiting_review",
            "COMPLETED": "completed",
        }
        status = status_map.get(study.get("status", ""), "unknown")
        return HumanTaskResult(
            provider_type=self.provider_type,
            external_task_id=external_task_id,
            status=status,
            submissions=[],
        )

    def list_submissions(self, external_task_id: str) -> list[dict[str, Any]]:
        resp = self._client.get(f"/studies/{external_task_id}/submissions/")
        resp.raise_for_status()
        data = resp.json()
        return [
            {
                "annotator_external_id": sub["participant_id"],
                "status": sub["status"],
                "started_at": sub.get("started_at"),
                "completed_at": sub.get("completed_at"),
            }
            for sub in data.get("results", [])
        ]

    def cancel_task_batch(self, external_task_id: str) -> None:
        resp = self._client.post(
            f"/studies/{external_task_id}/transition/",
            content=json.dumps({"action": "STOP"}),
        )
        resp.raise_for_status()

    def validate_webhook(self, payload: bytes, signature: str | None) -> bool:
        if not self._webhook_secret or not signature:
            return False
        expected = hmac.new(self._webhook_secret.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)
