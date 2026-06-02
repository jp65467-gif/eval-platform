"""Gold items API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from uuid import UUID

from app.db.session import get_db
from app.models.analytics import GoldItem
from app.models.datasets import DatasetItem
from app.services.gold.canary import create_canary_variant

router = APIRouter()


class GoldItemCreateRequest(BaseModel):
    rubric_version_id: str
    dataset_item_id: str
    gold_labels: dict
    create_canary: bool = True
    criteria: list[dict] = []


@router.post("")
def create_gold_item(request: GoldItemCreateRequest, db: Session = Depends(get_db)) -> dict:
    dataset_item = db.get(DatasetItem, UUID(request.dataset_item_id))
    if dataset_item is None:
        raise HTTPException(status_code=404, detail="Dataset item not found")

    canary_variant = None
    if request.create_canary and request.criteria:
        canary_variant = create_canary_variant(request.gold_labels, request.criteria)

    gold = GoldItem(
        rubric_version_id=UUID(request.rubric_version_id),
        dataset_item_id=UUID(request.dataset_item_id),
        gold_labels=request.gold_labels,
        llm_mislabeled_variant=canary_variant,
    )
    db.add(gold)
    db.commit()
    db.refresh(gold)
    return {
        "id": str(gold.id),
        "dataset_item_id": request.dataset_item_id,
        "has_canary": canary_variant is not None,
        "canary_flipped_criterion": (canary_variant or {}).get("__canary_flipped_criterion"),
    }


@router.get("")
def list_gold_items(rubric_version_id: str, db: Session = Depends(get_db)) -> dict:
    items = list(db.scalars(
        select(GoldItem).where(GoldItem.rubric_version_id == UUID(rubric_version_id))
    ))
    return {
        "items": [
            {
                "id": str(g.id),
                "dataset_item_id": str(g.dataset_item_id),
                "gold_labels": g.gold_labels,
                "has_canary": g.llm_mislabeled_variant is not None,
            }
            for g in items
        ]
    }
