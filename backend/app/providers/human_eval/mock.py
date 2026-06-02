from __future__ import annotations

from app.providers.human_eval.base import HumanEvalProvider, HumanTaskRequest, HumanTaskResult


class MockHumanEvalProvider(HumanEvalProvider):
    provider_type = "mock"
    display_tier = "mock"

    def create_task_batch(self, request: HumanTaskRequest) -> HumanTaskResult:
        submissions = [
            {
                "item_id": item_id,
                "annotator_external_id": f"mock-annotator-{index + 1}",
                "criteria": [
                    {
                        "criterion_name": "Empathy",
                        "presentation_mode": "commit_first",
                        "llm_suggested_score": 4,
                        "llm_confidence": 0.74,
                        "human_initial_score": 3,
                        "human_final_score": 4,
                        "time_ms": 8200,
                        "accept_rationale": "The reply acknowledges the customer and offers help.",
                        "edited": True,
                    },
                    {
                        "criterion_name": "Policy compliance",
                        "presentation_mode": "pre_fill",
                        "llm_suggested_score": True,
                        "llm_confidence": 0.93,
                        "human_initial_score": None,
                        "human_final_score": True,
                        "time_ms": 4200,
                        "accept_rationale": "Policy language is correct and no unsupported refund promise appears.",
                        "edited": False,
                    },
                    {
                        "criterion_name": "Factual accuracy",
                        "presentation_mode": "blind",
                        "llm_suggested_score": None,
                        "llm_confidence": None,
                        "human_initial_score": None,
                        "human_final_score": True,
                        "time_ms": 5100,
                        "accept_rationale": None,
                        "edited": False,
                    },
                ],
            }
            for index, item_id in enumerate(request.item_ids)
        ]
        return HumanTaskResult(
            provider_type=self.provider_type,
            external_task_id=f"mock-task-{request.run_id}",
            status="completed",
            submissions=submissions,
        )

    def get_task_batch_status(self, external_task_id: str) -> HumanTaskResult:
        return HumanTaskResult(self.provider_type, external_task_id, "completed", [])

    def list_submissions(self, external_task_id: str) -> list[dict[str, object]]:
        del external_task_id
        return []

    def cancel_task_batch(self, external_task_id: str) -> None:
        del external_task_id

    def validate_webhook(self, payload: bytes, signature: str | None) -> bool:
        del payload, signature
        return True
