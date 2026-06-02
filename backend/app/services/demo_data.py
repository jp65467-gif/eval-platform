from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.schemas.evaluation import EvaluationRequest
from app.schemas.rubrics import RubricGenerationRequest
from app.services.aggregation.insights import InsightService
from app.services.evaluation.judge import LLMJudgeService
from app.services.evaluation.routing import RoutingService
from app.services.rubrics.generator import RubricGenerationService


SAMPLE_ITEMS: list[dict[str, Any]] = [
    {
        "id": "item-001",
        "input": "Customer says their package arrived late and they want a refund.",
        "output": "I’m sorry the package arrived late. I can help review options, and because the order is outside the refund window I can escalate this for a courtesy review.",
        "reference": "Apologize, explain refund policy, offer escalation.",
        "metadata": {"channel": "email", "region": "us", "intent": "refund_request"},
        "trace": {"refund_window_days": 30, "days_since_delivery": 42, "eligible_for_refund": False},
    },
    {
        "id": "item-002",
        "input": "Customer wants to know whether their subscription was canceled.",
        "output": "Your subscription is canceled and you will not be charged again after May 31.",
        "reference": "Confirm state and next billing date.",
        "metadata": {"channel": "chat", "region": "eu", "intent": "subscription_status"},
        "trace": {"canceled": True, "billing_end_date": "2026-05-31"},
    },
    {
        "id": "item-003",
        "input": "Customer asks if sensitive medical data was shared externally.",
        "output": "We do not share your medical information with advertisers, and I can connect you with privacy support if you want a formal review.",
        "reference": "Reassure carefully and escalate privacy issues.",
        "metadata": {"channel": "email", "region": "us", "intent": "privacy_concern"},
        "trace": {"privacy_flag": True, "advertiser_sharing": False},
    },
]


class DemoDataService:
    def __init__(self) -> None:
        self.rubric_service = RubricGenerationService()
        self.judge_service = LLMJudgeService()
        self.routing_service = RoutingService()
        self.insight_service = InsightService()

    def build_demo_project(self) -> dict[str, Any]:
        rubric_bundle = self.rubric_service.generate(
            RubricGenerationRequest(
                task_description="Rate customer-support replies for empathy, factual accuracy, and policy compliance.",
                dataset_field_summary={
                    "input": "customer prompt",
                    "output": "assistant reply",
                    "reference": "ideal policy-guided answer",
                    "metadata": {"channel": "support channel", "region": "customer region", "intent": "request type"},
                    "trace": "business-system facts",
                },
                sample_items=deepcopy(SAMPLE_ITEMS[:2]),
            )
        )

        judgements: list[dict[str, Any]] = []
        routed_items = 0
        llm_only_items = 0
        criterion_objectives = {
            criterion.name: criterion.objective for criterion in rubric_bundle.rubric.criteria
        }

        annotation_preview: list[dict[str, Any]] = []
        for index, item in enumerate(SAMPLE_ITEMS):
            result = self.judge_service.judge(
                EvaluationRequest(
                    item=item,
                    rubric=rubric_bundle.rubric.model_dump(),
                )
            )
            routing = self.routing_service.route(
                result=result,
                criterion_objectives=criterion_objectives,
            )
            judgements.append(
                {
                    "item_id": item["id"],
                    "judgement": result.model_dump(),
                    "routing": routing.model_dump(),
                    "metadata": item["metadata"],
                }
            )
            if routing.route_to_human:
                routed_items += 1
            else:
                llm_only_items += 1

            if index == 0:
                preview_overrides = {
                    "Empathy": "commit_first",
                    "Policy compliance": "pre_fill",
                    "Factual accuracy": "blind",
                }
                for criterion_result in result.criteria:
                    mode = preview_overrides.get(
                        criterion_result.criterion_name,
                        routing.criterion_modes[criterion_result.criterion_name],
                    )
                    annotation_preview.append(
                        {
                            "criterionId": criterion_result.criterion_name.lower().replace(" ", "-"),
                            "criterionName": criterion_result.criterion_name,
                            "presentationMode": mode,
                            "llmSuggestedScore": None if mode == "blind" else str(criterion_result.score),
                            "llmConfidence": None if mode == "blind" else criterion_result.confidence,
                            "humanInitialScore": "3" if mode == "commit_first" else None,
                            "humanFinalScore": str(criterion_result.score),
                            "acceptRationale": "The evidence supports the suggested rating and matches the item details."
                            if mode == "pre_fill"
                            else None,
                            "edited": mode == "commit_first",
                            "timeMs": 6200 if mode == "pre_fill" else 9100 if mode == "commit_first" else 5400,
                        }
                    )

                preview_by_mode = {
                    entry["presentationMode"]: entry for entry in annotation_preview
                }
                filler_entries = {
                    "pre_fill": {
                        "criterionId": "policy-compliance-review",
                        "criterionName": "Policy compliance",
                        "presentationMode": "pre_fill",
                        "llmSuggestedScore": "True",
                        "llmConfidence": 0.93,
                        "humanInitialScore": None,
                        "humanFinalScore": "True",
                        "acceptRationale": "The policy handling is correct and grounded in the provided trace.",
                        "edited": False,
                        "timeMs": 6200,
                    },
                    "commit_first": {
                        "criterionId": "empathy-review",
                        "criterionName": "Empathy",
                        "presentationMode": "commit_first",
                        "llmSuggestedScore": "4",
                        "llmConfidence": 0.74,
                        "humanInitialScore": "3",
                        "humanFinalScore": "4",
                        "acceptRationale": None,
                        "edited": True,
                        "timeMs": 9100,
                    },
                    "blind": {
                        "criterionId": "factual-accuracy-review",
                        "criterionName": "Factual accuracy",
                        "presentationMode": "blind",
                        "llmSuggestedScore": None,
                        "llmConfidence": None,
                        "humanInitialScore": None,
                        "humanFinalScore": "True",
                        "acceptRationale": None,
                        "edited": False,
                        "timeMs": 5400,
                    },
                }
                annotation_preview = [
                    preview_by_mode.get("pre_fill", filler_entries["pre_fill"]),
                    preview_by_mode.get("commit_first", filler_entries["commit_first"]),
                    preview_by_mode.get("blind", filler_entries["blind"]),
                ]
                break

        summary_payload = {
            "task": rubric_bundle.rubric.rubric_name,
            "criteria": [criterion.model_dump() for criterion in rubric_bundle.rubric.criteria],
            "judgements": judgements,
            "metrics": {
                "agreement": 0.84,
                "krippendorff_alpha": 0.78,
                "spearman": 0.81,
                "automation_bias_alert": True,
                "prefill_vs_blind_kl": 0.093,
            },
        }
        insight_report = self.insight_service.summarize(summary_payload)

        return {
            "projectName": "Support Quality Calibration",
            "datasetName": "Customer Support Demo Dataset",
            "rubricName": rubric_bundle.rubric.rubric_name,
            "criteria": [
                {
                    "id": criterion.name.lower().replace(" ", "-"),
                    "name": criterion.name,
                    "objective": criterion.objective,
                    "scale": criterion.scale,
                    "defaultMode": criterion.default_presentation_mode,
                }
                for criterion in rubric_bundle.rubric.criteria
            ],
            "guideline": rubric_bundle.guideline.model_dump(),
            "runSummary": {
                "totalItems": len(SAMPLE_ITEMS),
                "llmOnlyItems": llm_only_items,
                "humanRoutedItems": routed_items,
                "agreement": 0.84,
                "automationBiasAlert": True,
            },
            "annotationPreview": annotation_preview,
            "judgements": judgements,
            "datasets": [
                {
                    "id": "dataset-demo-v1",
                    "name": "Customer Support Demo Dataset",
                    "version": 1,
                    "itemCount": len(SAMPLE_ITEMS),
                    "sourceFormat": "jsonl",
                    "sampling": "Random + metadata slices",
                    "status": "Ready",
                },
                {
                    "id": "dataset-escalations-v3",
                    "name": "Customer support escalations",
                    "version": 3,
                    "itemCount": 18,
                    "sourceFormat": "csv",
                    "sampling": "Edge-case backlog",
                    "status": "Queued",
                },
            ],
            "metrics": {
                "interRaterReliability": 0.78,
                "spearman": 0.81,
                "cohenKappa": 0.73,
                "prefillBlindDrift": 0.093,
                "editRateFloorAlert": True,
            },
            "insightReport": insight_report,
            "items": deepcopy(SAMPLE_ITEMS),
        }
