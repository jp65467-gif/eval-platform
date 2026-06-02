from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.core import RoutingPolicy
from app.models.datasets import Dataset, DatasetItem, DatasetVersion
from app.models.evaluation import EvaluationRun, EvaluationRunItem, LLMJudgement, LLMJudgementCriterion
from app.models.rubrics import Guideline, Rubric, RubricCriterion, RubricVersion
from app.schemas.evaluation import LLMJudgeResult, RoutingDecision
from app.schemas.persistence import PersistedDatasetSummary, PersistedRunSummary

DEMO_ROUTING_POLICY_ID = UUID("00000000-0000-0000-0000-000000000001")


def _coerce_uuid(value: str | None) -> UUID:
    return UUID(value) if value else DEMO_ROUTING_POLICY_ID


class RoutingPolicyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_for_project(self, project_id: str) -> str | None:
        policy = self.db.scalar(select(RoutingPolicy.id).where(RoutingPolicy.project_id == UUID(project_id)).limit(1))
        return str(policy) if policy else None


class DatasetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_datasets(self) -> list[PersistedDatasetSummary]:
        rows = self.db.execute(
            select(Dataset, DatasetVersion)
            .join(DatasetVersion, DatasetVersion.dataset_id == Dataset.id)
            .order_by(Dataset.created_at.desc(), DatasetVersion.version_number.desc())
        ).all()
        return [
            PersistedDatasetSummary(
                id=str(version.id),
                name=dataset.name,
                version=version.version_number,
                itemCount=version.item_count,
                sourceFormat=version.source_format,
            )
            for dataset, version in rows
        ]

    def get_dataset_items(self, dataset_version_id: str) -> list[DatasetItem]:
        return list(
            self.db.scalars(
                select(DatasetItem)
                .where(DatasetItem.dataset_version_id == UUID(dataset_version_id))
                .order_by(DatasetItem.row_index.asc())
            )
        )

    def create_dataset(
        self,
        *,
        project_id: str,
        name: str,
        description: str | None,
        source_format: str,
        schema_mapping: dict[str, Any],
        items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        dataset = Dataset(project_id=UUID(project_id), name=name, description=description, latest_version_number=1)
        self.db.add(dataset)
        self.db.flush()
        version = DatasetVersion(
            dataset_id=dataset.id,
            version_number=1,
            source_file_key=f"datasets/{dataset.id}/v1.{source_format}",
            source_format=source_format,
            schema_mapping=schema_mapping,
            item_count=len(items),
        )
        self.db.add(version)
        self.db.flush()
        for index, item in enumerate(items):
            self.db.add(
                DatasetItem(
                    dataset_version_id=version.id,
                    row_index=index,
                    external_id=str(item.get('id') or f'row-{index + 1:04d}'),
                    payload=item,
                    item_metadata=item.get('metadata') or {},
                )
            )
        self.db.commit()
        self.db.refresh(dataset)
        return {
            'dataset_id': str(dataset.id),
            'dataset_version_id': str(version.id),
            'name': dataset.name,
            'item_count': len(items),
            'source_format': source_format,
        }


class RubricRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_rubrics(self) -> list[dict[str, Any]]:
        rows = self.db.execute(
            select(Rubric, RubricVersion)
            .join(RubricVersion, RubricVersion.rubric_id == Rubric.id)
            .order_by(Rubric.created_at.desc(), RubricVersion.version_number.desc())
        ).all()
        return [
            {
                'id': str(version.id),
                'rubricId': str(rubric.id),
                'name': rubric.name,
                'version': version.version_number,
                'taskDescription': version.task_description,
            }
            for rubric, version in rows
        ]

    def get_criterion_id_map(self, rubric_version_id: str) -> dict[str, str]:
        criteria = self.db.scalars(select(RubricCriterion).where(RubricCriterion.rubric_version_id == UUID(rubric_version_id)))
        return {criterion.name: str(criterion.id) for criterion in criteria}

    def create_rubric(
        self,
        *,
        project_id: str,
        name: str,
        description: str | None,
        task_description: str,
        annotation_schema: dict[str, Any],
        criteria: list[dict[str, Any]],
        guideline: dict[str, Any],
    ) -> dict[str, Any]:
        rubric = Rubric(project_id=UUID(project_id), name=name, description=description, latest_version_number=1)
        self.db.add(rubric)
        self.db.flush()
        version = RubricVersion(
            rubric_id=rubric.id,
            version_number=1,
            task_description=task_description,
            annotation_schema=annotation_schema,
            prompt_version='v1',
        )
        self.db.add(version)
        self.db.flush()
        for criterion in criteria:
            self.db.add(
                RubricCriterion(
                    rubric_version_id=version.id,
                    name=str(criterion['name']),
                    definition=str(criterion.get('definition', '')),
                    objective=bool(criterion.get('objective', False)),
                    scale_type=str(criterion.get('scale') or criterion.get('scale_type') or 'binary'),
                    anchors=criterion.get('anchors') or [],
                    positive_example=str(criterion.get('positive_example', '')),
                    negative_example=str(criterion.get('negative_example', '')),
                    default_presentation_mode=str(criterion.get('default_presentation_mode', 'blind')),
                )
            )
        self.db.add(
            Guideline(
                rubric_version_id=version.id,
                markdown=str(guideline.get('markdown', '')),
                dos=guideline.get('dos') or [],
                donts=guideline.get('donts') or [],
                pitfalls=guideline.get('pitfalls') or [],
                calibration_examples=guideline.get('calibration_examples') or [],
            )
        )
        self.db.commit()
        self.db.refresh(rubric)
        return {
            'rubric_id': str(rubric.id),
            'rubric_version_id': str(version.id),
            'name': rubric.name,
            'criteria_count': len(criteria),
        }


class EvaluationRunRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_runs(self) -> list[PersistedRunSummary]:
        runs = list(self.db.scalars(select(EvaluationRun).order_by(EvaluationRun.created_at.desc())))
        payload: list[PersistedRunSummary] = []
        for run in runs:
            item_count = int(self.db.scalar(select(func.count()).select_from(EvaluationRunItem).where(EvaluationRunItem.evaluation_run_id == run.id)) or 0)
            judgement_count = int(
                self.db.scalar(
                    select(func.count())
                    .select_from(LLMJudgement)
                    .join(EvaluationRunItem, EvaluationRunItem.id == LLMJudgement.evaluation_run_item_id)
                    .where(EvaluationRunItem.evaluation_run_id == run.id)
                )
                or 0
            )
            human_routed_items = int(
                self.db.scalar(
                    select(func.count())
                    .select_from(EvaluationRunItem)
                    .where(EvaluationRunItem.evaluation_run_id == run.id, EvaluationRunItem.llm_routed_to_human.is_(True))
                )
                or 0
            )
            payload.append(
                PersistedRunSummary(
                    id=str(run.id),
                    name=run.name,
                    status=run.status,
                    itemCount=item_count,
                    llmJudgements=judgement_count,
                    humanRoutedItems=human_routed_items,
                )
            )
        return payload

    def get_run_items(self, evaluation_run_id: str) -> list[EvaluationRunItem]:
        return list(
            self.db.scalars(
                select(EvaluationRunItem)
                .where(EvaluationRunItem.evaluation_run_id == UUID(evaluation_run_id))
                .order_by(EvaluationRunItem.created_at.asc())
            )
        )

    def create_run(
        self,
        *,
        project_id: str,
        dataset_version_id: str,
        rubric_version_id: str,
        name: str,
        routing_policy_id: str | None,
        sample_item_ids: list[str],
    ) -> dict[str, Any]:
        run = EvaluationRun(
            project_id=UUID(project_id),
            dataset_version_id=UUID(dataset_version_id),
            rubric_version_id=UUID(rubric_version_id),
            routing_policy_id=_coerce_uuid(routing_policy_id),
            name=name,
            status='draft',
            summary={'sample_item_count': len(sample_item_ids)},
        )
        self.db.add(run)
        self.db.flush()
        for item_id in sample_item_ids:
            self.db.add(
                EvaluationRunItem(
                    evaluation_run_id=run.id,
                    dataset_item_id=UUID(item_id),
                    llm_routed_to_human=False,
                    human_review_tier='standard',
                    routing_reasons=[],
                    criterion_modes={},
                )
            )
        self.db.commit()
        self.db.refresh(run)
        return {
            'evaluation_run_id': str(run.id),
            'name': run.name,
            'status': run.status,
            'sample_item_count': len(sample_item_ids),
        }

    def persist_judgement(
        self,
        *,
        evaluation_run_item_id: str,
        result: LLMJudgeResult,
        routing: RoutingDecision,
        provider: str,
        model: str,
        prompt_name: str,
        prompt_version: str,
        criterion_id_map: dict[str, str],
    ) -> dict[str, Any]:
        run_item = self.db.get(EvaluationRunItem, UUID(evaluation_run_item_id))
        if run_item is None:
            raise ValueError('Evaluation run item not found')
        run_item.llm_routed_to_human = routing.route_to_human
        run_item.human_review_tier = routing.human_review_tier
        run_item.routing_reasons = routing.routing_reasons
        run_item.criterion_modes = routing.criterion_modes

        judgement = LLMJudgement(
            evaluation_run_item_id=run_item.id,
            provider=provider,
            model=model,
            prompt_name=prompt_name,
            prompt_version=prompt_version,
            overall_confidence=result.overall_confidence,
            summary=result.summary,
            raw_response=result.model_dump(),
            token_usage={},
            latency_ms=0,
        )
        self.db.add(judgement)
        self.db.flush()
        for criterion in result.criteria:
            criterion_id = criterion_id_map.get(criterion.criterion_name)
            if criterion_id is None:
                continue
            self.db.add(
                LLMJudgementCriterion(
                    llm_judgement_id=judgement.id,
                    rubric_criterion_id=UUID(criterion_id),
                    score={'value': criterion.score},
                    evidence=criterion.evidence,
                    confidence=criterion.confidence,
                    failed=criterion.failed,
                )
            )
        self.db.commit()
        return {
            'llm_judgement_id': str(judgement.id),
            'route_to_human': routing.route_to_human,
        }

    def get_flat_annotation_rows(self, evaluation_run_id: str) -> list[dict[str, Any]]:
        from app.models.evaluation import HumanAnnotation, HumanAnnotationCriterion, HumanTask, HumanTaskItem
        from app.models.datasets import DatasetItem
        from app.models.rubrics import RubricCriterion

        run_items = self.get_run_items(evaluation_run_id)
        rows: list[dict[str, Any]] = []
        for run_item in run_items:
            dataset_item = self.db.get(DatasetItem, run_item.dataset_item_id)
            item_payload = dataset_item.payload if dataset_item else {}

            # LLM judgement for this run item
            llm_j = self.db.scalar(
                select(LLMJudgement).where(LLMJudgement.evaluation_run_item_id == run_item.id).limit(1)
            )
            llm_criteria = {}
            if llm_j:
                for jc in self.db.scalars(
                    select(LLMJudgementCriterion).where(LLMJudgementCriterion.llm_judgement_id == llm_j.id)
                ):
                    crit = self.db.get(RubricCriterion, jc.rubric_criterion_id)
                    if crit:
                        llm_criteria[crit.name] = {"score": jc.score, "confidence": float(jc.confidence)}

            # Human annotations
            task_items = list(self.db.scalars(
                select(HumanTaskItem).where(HumanTaskItem.evaluation_run_item_id == run_item.id)
            ))
            for task_item in task_items:
                annotations = list(self.db.scalars(
                    select(HumanAnnotation).where(HumanAnnotation.human_task_item_id == task_item.id)
                ))
                for ann in annotations:
                    criteria_rows = list(self.db.scalars(
                        select(HumanAnnotationCriterion).where(HumanAnnotationCriterion.human_annotation_id == ann.id)
                    ))
                    for ac in criteria_rows:
                        crit = self.db.get(RubricCriterion, ac.rubric_criterion_id)
                        crit_name = crit.name if crit else str(ac.rubric_criterion_id)
                        llm_info = llm_criteria.get(crit_name, {})
                        rows.append({
                            "item_id": str(run_item.dataset_item_id),
                            "input": item_payload.get("input", ""),
                            "output": item_payload.get("output", ""),
                            "criterion_name": crit_name,
                            "presentation_mode": ac.presentation_mode,
                            "llm_suggested_score": (ac.llm_suggested_score or {}).get("value") if ac.llm_suggested_score else llm_info.get("score", {}).get("value"),
                            "llm_confidence": float(ac.llm_confidence) if ac.llm_confidence else llm_info.get("confidence"),
                            "human_initial_score": (ac.human_initial_score or {}).get("value") if ac.human_initial_score else None,
                            "human_final_score": (ac.human_final_score or {}).get("value") if ac.human_final_score else None,
                            "edited": ac.edited,
                            "time_ms": ac.time_ms,
                            "accept_rationale": ac.accept_rationale or "",
                            "was_canary": ac.was_canary,
                            "confirmed_mislabeled_canary": ac.confirmed_mislabeled_canary,
                            "overall_llm_confidence": float(llm_j.overall_confidence) if llm_j else None,
                            "llm_summary": llm_j.summary if llm_j else "",
                        })
        return rows

    def get_run_summary(self, evaluation_run_id: str) -> dict[str, Any] | None:
        from app.models.analytics import InsightReport
        from app.models.core import Project
        from app.models.rubrics import Rubric, RubricVersion

        run = self.db.get(EvaluationRun, evaluation_run_id)
        if run is None:
            return None
        rubric_version = self.db.get(RubricVersion, run.rubric_version_id)
        rubric = self.db.get(Rubric, rubric_version.rubric_id) if rubric_version else None
        project = self.db.get(Project, run.project_id)
        insight = self.db.scalar(
            select(InsightReport).where(InsightReport.evaluation_run_id == run.id).limit(1)
        )
        rows = self.get_flat_annotation_rows(str(run.id))
        from app.services.aggregation.metrics import aggregate_scores
        human_anns = [r for r in rows if r.get("human_final_score") is not None]
        llm_anns = [{"criterion_name": r["criterion_name"], "score": r.get("llm_suggested_score"), "confidence": r.get("llm_confidence")} for r in rows]
        criteria_stats = aggregate_scores(human_anns, llm_anns)
        return {
            "run_id": str(run.id),
            "project_name": project.name if project else "",
            "rubric_name": rubric.name if rubric else "",
            "metrics": run.summary,
            "insight_report": insight.report_markdown if insight else "",
            "criteria_stats": criteria_stats,
        }

    def ensure_run_item(self, *, evaluation_run_id: str, dataset_item_id: str) -> str:
        existing = self.db.scalar(
            select(EvaluationRunItem.id).where(
                EvaluationRunItem.evaluation_run_id == UUID(evaluation_run_id),
                EvaluationRunItem.dataset_item_id == UUID(dataset_item_id),
            )
        )
        if existing:
            return str(existing)
        run_item = EvaluationRunItem(
            evaluation_run_id=UUID(evaluation_run_id),
            dataset_item_id=UUID(dataset_item_id),
            llm_routed_to_human=False,
            human_review_tier='standard',
            routing_reasons=[],
            criterion_modes={},
        )
        self.db.add(run_item)
        self.db.commit()
        self.db.refresh(run_item)
        return str(run_item.id)
