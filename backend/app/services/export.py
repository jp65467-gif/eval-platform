"""Export service: CSV, JSONL, and PDF report generation."""
from __future__ import annotations

import csv
import io
import json
from typing import Any


def export_csv(rows: list[dict[str, Any]], columns: list[str] | None = None) -> bytes:
    if not rows:
        return b""
    cols = columns or list(rows[0].keys())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def export_jsonl(rows: list[dict[str, Any]]) -> bytes:
    lines = [json.dumps(row, default=str) for row in rows]
    return "\n".join(lines).encode("utf-8")


def export_pdf_report(
    project_name: str,
    rubric_name: str,
    metrics: dict[str, Any],
    insight_report: str,
    criteria_stats: dict[str, Any],
) -> bytes:
    """
    Generates a minimal PDF report as plain-text bytes wrapped in a PDF envelope.
    For production, swap this with reportlab or weasyprint.
    """
    lines = [
        f"EVALUATION REPORT: {project_name}",
        f"Rubric: {rubric_name}",
        "",
        "=== METRICS ===",
        f"Inter-rater reliability (Krippendorff alpha): {metrics.get('krippendorff_alpha', 'N/A')}",
        f"Human-LLM Spearman rho: {metrics.get('spearman', 'N/A')}",
        f"Cohen's kappa: {metrics.get('cohens_kappa', 'N/A')}",
        f"Automation bias alert: {metrics.get('automation_bias_alert', False)}",
        f"Pre-fill vs blind KL divergence: {metrics.get('prefill_blind_kl', 'N/A')}",
        "",
        "=== PER-CRITERION BREAKDOWN ===",
    ]
    for criterion, stats in criteria_stats.items():
        lines.append(f"  {criterion}:")
        lines.append(f"    Human mean: {stats.get('human_mean', 'N/A')}")
        lines.append(f"    LLM mean: {stats.get('llm_mean', 'N/A')}")
        lines.append(f"    Human-LLM agreement (Spearman): {stats.get('human_llm_spearman', 'N/A')}")
        lines.append(f"    Majority vote: {stats.get('majority_vote', 'N/A')}")

    lines += ["", "=== INSIGHT REPORT ===", insight_report]

    text = "\n".join(lines)
    # Escape PDF special characters and enforce max length
    safe_text = text[:2000].replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    safe_text = "".join(c for c in safe_text if ord(c) < 128)  # ASCII-only for Courier

    stream_bytes = f"BT /F1 10 Tf 40 750 Td ({safe_text}) Tj ET".encode("utf-8")
    stream_len = len(stream_bytes)

    pdf_content = f"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj
4 0 obj<</Length {stream_len}>>
stream
""".encode("utf-8") + stream_bytes + f"""
endstream
endobj
5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Courier>>endobj
xref
0 6
trailer<</Size 6/Root 1 0 R>>
startxref
0
%%EOF""".encode("utf-8")
    return pdf_content


def build_annotation_export_rows(
    items: list[dict[str, Any]],
    llm_judgements: list[dict[str, Any]],
    human_annotations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Flatten items + judgements + annotations into export rows."""
    item_map = {str(it.get("id", it.get("item_id", ""))): it for it in items}
    llm_map: dict[str, list[dict[str, Any]]] = {}
    for j in llm_judgements:
        item_id = str(j.get("item_id", ""))
        llm_map.setdefault(item_id, []).append(j)

    rows = []
    for ann in human_annotations:
        item_id = str(ann.get("item_id", ""))
        item = item_map.get(item_id, {})
        llm = llm_map.get(item_id, [{}])[0]
        rows.append({
            "item_id": item_id,
            "input": item.get("input", ""),
            "output": item.get("output", ""),
            "criterion_name": ann.get("criterion_name", ""),
            "presentation_mode": ann.get("presentation_mode", ""),
            "llm_suggested_score": ann.get("llm_suggested_score"),
            "llm_confidence": ann.get("llm_confidence"),
            "human_initial_score": ann.get("human_initial_score"),
            "human_final_score": ann.get("human_final_score"),
            "edited": ann.get("edited", False),
            "time_ms": ann.get("time_ms", 0),
            "accept_rationale": ann.get("accept_rationale", ""),
            "was_canary": ann.get("was_canary", False),
            "confirmed_mislabeled_canary": ann.get("confirmed_mislabeled_canary", False),
            "llm_overall_confidence": llm.get("overall_confidence"),
            "llm_summary": llm.get("summary", ""),
        })
    return rows
