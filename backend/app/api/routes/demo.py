from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.bootstrap import BootstrapService
from app.services.demo_data import DemoDataService

router = APIRouter()
service = DemoDataService()


@router.get("/demo")
def get_demo() -> dict[str, str]:
    return {"message": "Eval Platform API demo route"}


@router.post('/demo/bootstrap')
def bootstrap_demo(db: Session = Depends(get_db)) -> dict:
    result = BootstrapService(db).ensure_seed_data()
    return {
        'organization_id': result.organization_id,
        'workspace_id': result.workspace_id,
        'project_id': result.project_id,
        'routing_policy_id': result.routing_policy_id,
        'dataset_version_id': result.dataset_version_id,
        'rubric_version_id': result.rubric_version_id,
        'evaluation_run_id': result.evaluation_run_id,
    }


@router.get("/demo/project")
def get_demo_project() -> dict:
    return service.build_demo_project()
