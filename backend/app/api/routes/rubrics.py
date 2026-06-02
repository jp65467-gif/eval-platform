from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from uuid import UUID

from app.db.session import get_db
from app.models.rubrics import Rubric, RubricTemplate, RubricVersion
from app.schemas.api import RubricCreateRequest
from app.schemas.rubrics import RubricGenerationRequest
from app.services.repositories import RubricRepository
from app.services.rubrics.generator import RubricGenerationService

router = APIRouter()
service = RubricGenerationService()


@router.get("")
def list_rubrics(db: Session = Depends(get_db)) -> dict:
    repo = RubricRepository(db)
    records = repo.list_rubrics()
    return {"items": records}


@router.post("")
def create_rubric(request: RubricCreateRequest, db: Session = Depends(get_db)) -> dict:
    repo = RubricRepository(db)
    return repo.create_rubric(
        project_id=request.project_id,
        name=request.name,
        description=request.description,
        task_description=request.task_description,
        annotation_schema=request.annotation_schema,
        criteria=request.criteria,
        guideline=request.guideline,
    )


@router.post("/generate")
def generate_rubric(request: RubricGenerationRequest) -> dict:
    return service.generate(request).model_dump()


# ---------------------------------------------------------------------------
# Rubric templates
# ---------------------------------------------------------------------------

class TemplateCreateRequest(BaseModel):
    workspace_id: str
    rubric_version_id: str
    name: str
    tags: list[str] = []


@router.post("/templates")
def save_as_template(request: TemplateCreateRequest, db: Session = Depends(get_db)) -> dict:
    rv = db.get(RubricVersion, UUID(request.rubric_version_id))
    if rv is None:
        raise HTTPException(status_code=404, detail="Rubric version not found")
    template = RubricTemplate(
        workspace_id=UUID(request.workspace_id),
        rubric_version_id=rv.id,
        name=request.name,
        tags=request.tags,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return {"id": str(template.id), "name": template.name, "rubric_version_id": str(rv.id)}


@router.get("/templates")
def list_templates(workspace_id: str, db: Session = Depends(get_db)) -> dict:
    templates = list(db.scalars(
        select(RubricTemplate).where(RubricTemplate.workspace_id == UUID(workspace_id))
    ))
    return {
        "items": [
            {"id": str(t.id), "name": t.name, "rubric_version_id": str(t.rubric_version_id), "tags": t.tags}
            for t in templates
        ]
    }


@router.post("/templates/{template_id}/fork")
def fork_from_template(template_id: str, project_id: str, db: Session = Depends(get_db)) -> dict:
    """Create a new rubric in project_id by copying a template's rubric version."""
    template = db.get(RubricTemplate, UUID(template_id))
    if template is None:
        raise HTTPException(status_code=404, detail="Template not found")
    rv = db.get(RubricVersion, template.rubric_version_id)
    if rv is None:
        raise HTTPException(status_code=404, detail="Rubric version not found")
    rubric = db.get(Rubric, rv.rubric_id)
    if rubric is None:
        raise HTTPException(status_code=404, detail="Rubric not found")

    from app.models.rubrics import Guideline, RubricCriterion
    criteria = list(db.scalars(select(RubricCriterion).where(RubricCriterion.rubric_version_id == rv.id)))
    guideline = db.scalar(select(Guideline).where(Guideline.rubric_version_id == rv.id))

    repo = RubricRepository(db)
    return repo.create_rubric(
        project_id=project_id,
        name=f"{rubric.name} (from template)",
        description=rubric.description,
        task_description=rv.task_description,
        annotation_schema=rv.annotation_schema,
        criteria=[
            {
                "name": c.name,
                "definition": c.definition,
                "objective": c.objective,
                "scale_type": c.scale_type,
                "anchors": c.anchors,
                "positive_example": c.positive_example,
                "negative_example": c.negative_example,
                "default_presentation_mode": c.default_presentation_mode,
            }
            for c in criteria
        ],
        guideline={
            "markdown": guideline.markdown if guideline else "",
            "dos": guideline.dos if guideline else [],
            "donts": guideline.donts if guideline else [],
            "pitfalls": guideline.pitfalls if guideline else [],
            "calibration_examples": guideline.calibration_examples if guideline else [],
        },
    )

