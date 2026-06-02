"""Export API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.aggregation.metrics import aggregate_scores, cohens_kappa, krippendorffs_alpha, spearman_rho
from app.services.export import build_annotation_export_rows, export_csv, export_jsonl, export_pdf_report
from app.services.repositories import EvaluationRunRepository

router = APIRouter()


def _get_run_export_data(run_id: str, db: Session) -> dict:
    repo = EvaluationRunRepository(db)
    items = repo.get_run_items(run_id)
    if not items:
        raise HTTPException(status_code=404, detail="Run not found or has no items")
    return {"items": items, "run_id": run_id}


@router.get("/{run_id}/export/csv")
def export_run_csv(run_id: str, db: Session = Depends(get_db)) -> Response:
    repo = EvaluationRunRepository(db)
    rows = repo.get_flat_annotation_rows(run_id)
    content = export_csv(rows)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=eval_run_{run_id[:8]}.csv"},
    )


@router.get("/{run_id}/export/jsonl")
def export_run_jsonl(run_id: str, db: Session = Depends(get_db)) -> Response:
    repo = EvaluationRunRepository(db)
    rows = repo.get_flat_annotation_rows(run_id)
    content = export_jsonl(rows)
    return Response(
        content=content,
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f"attachment; filename=eval_run_{run_id[:8]}.jsonl"},
    )


@router.get("/{run_id}/export/pdf")
def export_run_pdf(run_id: str, db: Session = Depends(get_db)) -> Response:
    repo = EvaluationRunRepository(db)
    run_summary = repo.get_run_summary(run_id)
    if not run_summary:
        raise HTTPException(status_code=404, detail="Run not found")
    content = export_pdf_report(
        project_name=run_summary.get("project_name", ""),
        rubric_name=run_summary.get("rubric_name", ""),
        metrics=run_summary.get("metrics", {}),
        insight_report=run_summary.get("insight_report", ""),
        criteria_stats=run_summary.get("criteria_stats", {}),
    )
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=eval_report_{run_id[:8]}.pdf"},
    )


@router.get("/{run_id}/summary")
def get_run_summary(run_id: str, db: Session = Depends(get_db)) -> dict:
    repo = EvaluationRunRepository(db)
    summary = repo.get_run_summary(run_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Run not found")
    return summary


@router.get("/{run_id}/metrics")
def get_run_metrics(run_id: str, db: Session = Depends(get_db)) -> dict:
    repo = EvaluationRunRepository(db)
    rows = repo.get_flat_annotation_rows(run_id)
    if not rows:
        return {"criteria": {}, "overall": {}}

    human_anns = [r for r in rows if r.get("human_final_score") is not None]
    llm_anns = [
        {"criterion_name": r["criterion_name"], "score": r.get("llm_suggested_score"), "confidence": r.get("llm_confidence")}
        for r in rows
    ]
    criteria_stats = aggregate_scores(human_anns, llm_anns)

    # Overall IRR across all criteria
    all_human = [r.get("human_final_score") for r in human_anns if r.get("human_final_score") is not None]
    all_llm = [r.get("llm_suggested_score") for r in rows if r.get("llm_suggested_score") is not None]

    return {
        "criteria": criteria_stats,
        "overall": {
            "human_annotation_count": len(human_anns),
            "llm_judgement_count": len(llm_anns),
        },
    }
