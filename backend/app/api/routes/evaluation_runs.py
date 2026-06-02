from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api import EvaluationRunCreateRequest
from app.schemas.evaluation import EvaluationRequest
from app.services.evaluation.judge import LLMJudgeService
from app.services.evaluation.routing import RoutingService
from app.services.repositories import EvaluationRunRepository

router = APIRouter()
judge_service = LLMJudgeService()
routing_service = RoutingService()


@router.get("")
def list_runs(db: Session = Depends(get_db)) -> dict:
    repo = EvaluationRunRepository(db)
    records = repo.list_runs()
    return {"items": [{"id": str(run.id), "name": run.name, "status": run.status} for run in records]}


@router.post("")
def create_run(request: EvaluationRunCreateRequest, db: Session = Depends(get_db)) -> dict:
    repo = EvaluationRunRepository(db)
    return repo.create_run(
        project_id=request.project_id,
        dataset_version_id=request.dataset_version_id,
        rubric_version_id=request.rubric_version_id,
        name=request.name,
        routing_policy_id=request.routing_policy_id,
        sample_item_ids=request.sample_item_ids,
    )


@router.post("/judge")
def judge_item(request: EvaluationRequest) -> dict:
    result = judge_service.judge(request)
    criterion_objectives = {
        criterion.get("name", ""): bool(criterion.get("objective", False))
        for criterion in request.rubric.get("criteria", [])
    }
    routing = routing_service.route(result=result, criterion_objectives=criterion_objectives)
    return {"judgement": result.model_dump(), "routing": routing.model_dump()}
