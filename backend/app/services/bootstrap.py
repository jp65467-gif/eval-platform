from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.core import Organization, Project, RoutingPolicy, Workspace
from app.services.demo_data import SAMPLE_ITEMS, DemoDataService
from app.services.repositories import DatasetRepository, EvaluationRunRepository, RubricRepository


@dataclass(slots=True)
class BootstrapResult:
    organization_id: str
    workspace_id: str
    project_id: str
    routing_policy_id: str
    dataset_version_id: str
    rubric_version_id: str
    evaluation_run_id: str


class BootstrapService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.demo_service = DemoDataService()
        self.dataset_repo = DatasetRepository(db)
        self.rubric_repo = RubricRepository(db)
        self.run_repo = EvaluationRunRepository(db)

    def ensure_seed_data(self) -> BootstrapResult:
        existing = self.db.scalar(select(Project).where(Project.name == 'Support Quality Calibration'))
        if existing is not None:
            routing = self.db.scalar(select(RoutingPolicy).where(RoutingPolicy.project_id == existing.id))
            dataset = self.db.scalar(select(Project.name).where(Project.id == existing.id))
            run = self.db.scalar(select(Project.id).where(Project.id == existing.id))
            return BootstrapResult(
                organization_id=str(self.db.scalar(select(Organization.id).limit(1))),
                workspace_id=str(existing.workspace_id),
                project_id=str(existing.id),
                routing_policy_id=str(routing.id) if routing else '',
                dataset_version_id='',
                rubric_version_id='',
                evaluation_run_id=str(run) if run else '',
            )

        organization = Organization(name='Demo Organization')
        self.db.add(organization)
        self.db.flush()

        workspace = Workspace(organization_id=organization.id, name='Demo Workspace', slug='demo-workspace')
        self.db.add(workspace)
        self.db.flush()

        project = Project(
            workspace_id=workspace.id,
            name='Support Quality Calibration',
            description='Hybrid evaluation demo project.',
            default_human_review_tier='standard',
        )
        self.db.add(project)
        self.db.flush()

        routing_policy = RoutingPolicy(
            project_id=project.id,
            name='Default routing',
            min_llm_confidence=0.85,
            random_human_sample_rate=0.1,
            blind_control_rate=0.1,
            route_failed_criteria=True,
            route_disagreement_prediction=True,
            config={'tiers': {'standard': 'standard', 'premium': 'premium'}},
        )
        self.db.add(routing_policy)
        self.db.commit()
        self.db.refresh(project)
        self.db.refresh(routing_policy)

        demo_project = self.demo_service.build_demo_project()
        dataset_result = self.dataset_repo.create_dataset(
            project_id=str(project.id),
            name=demo_project['datasetName'],
            description='Seeded demo dataset',
            source_format='jsonl',
            schema_mapping={
                'input': 'input',
                'output': 'output',
                'reference': 'reference',
                'metadata': 'metadata',
                'trace': 'trace',
            },
            items=SAMPLE_ITEMS,
        )
        rubric_result = self.rubric_repo.create_rubric(
            project_id=str(project.id),
            name=demo_project['rubricName'],
            description='Seeded demo rubric',
            task_description='Rate customer-support replies for empathy, factual accuracy, and policy compliance.',
            annotation_schema={'version': 1, 'type': 'guarded-prefill-form'},
            criteria=[
                {
                    'name': criterion['name'],
                    'definition': criterion['name'],
                    'objective': criterion['objective'],
                    'scale': criterion['scale'],
                    'anchors': [],
                    'positive_example': 'Positive example',
                    'negative_example': 'Negative example',
                    'default_presentation_mode': criterion['defaultMode'],
                }
                for criterion in demo_project['criteria']
            ],
            guideline=demo_project['guideline'],
        )
        run_result = self.run_repo.create_run(
            project_id=str(project.id),
            dataset_version_id=dataset_result['dataset_version_id'],
            rubric_version_id=rubric_result['rubric_version_id'],
            name='Seeded evaluation run',
            routing_policy_id=str(routing_policy.id),
            sample_item_ids=[],
        )
        return BootstrapResult(
            organization_id=str(organization.id),
            workspace_id=str(workspace.id),
            project_id=str(project.id),
            routing_policy_id=str(routing_policy.id),
            dataset_version_id=dataset_result['dataset_version_id'],
            rubric_version_id=rubric_result['rubric_version_id'],
            evaluation_run_id=run_result['evaluation_run_id'],
        )
