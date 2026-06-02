from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.api import AnnotationSubmissionRequest
from app.services.annotation_session import AnnotationSessionService

router = APIRouter()
service = AnnotationSessionService()


@router.get('/tasks/{task_token}')
def get_annotation_task(task_token: str) -> dict:
    try:
        task = service.get_task(task_token)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Task not found') from exc
    return {
        'task_token': task.task_token,
        'item': task.item,
        'criteria': task.criteria,
        'guideline': task.guideline,
        'submitted': task.submitted,
    }


@router.post('/tasks/{task_token}/submit')
def submit_annotation(task_token: str, request: AnnotationSubmissionRequest) -> dict:
    if request.task_token != task_token:
        raise HTTPException(status_code=400, detail='Task token mismatch')
    try:
        return service.submit(task_token, request.criteria)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Task not found') from exc
