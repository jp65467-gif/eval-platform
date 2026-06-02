from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api import DatasetCreateRequest
from app.services.datasets.parser import DatasetParserService
from app.services.demo_data import DemoDataService
from app.services.repositories import DatasetRepository

router = APIRouter()
parser_service = DatasetParserService()
demo_service = DemoDataService()


@router.get("")
def list_datasets(db: Session = Depends(get_db)) -> dict:
    repo = DatasetRepository(db)
    records = repo.list_datasets()
    if records:
        return {
            "items": [
                {
                    "id": str(dataset.id),
                    "name": dataset.name,
                    "version": dataset.latest_version_number,
                    "itemCount": 0,
                    "sourceFormat": "stored",
                    "sampling": "configured",
                    "status": "Ready",
                }
                for dataset in records
            ]
        }
    project = demo_service.build_demo_project()
    return {"items": project["datasets"]}


@router.post("")
def create_dataset(request: DatasetCreateRequest, db: Session = Depends(get_db)) -> dict:
    repo = DatasetRepository(db)
    return repo.create_dataset(
        project_id=request.project_id,
        name=request.name,
        description=request.description,
        source_format=request.source_format,
        schema_mapping=request.schema_mapping,
        items=request.items,
    )


@router.post("/parse")
async def parse_dataset(file: UploadFile = File(...)) -> dict:
    content = await file.read()
    parsed = parser_service.parse_bytes(filename=file.filename or 'dataset.csv', content=content)
    return {
        'source_format': parsed.source_format,
        'field_summary': parsed.field_summary,
        'items': parsed.items[:10],
        'item_count': len(parsed.items),
    }
