"""
Seed script: creates a complete demo workspace with:
- Organization, workspace, project, routing policy
- Dataset (50 customer-support reply pairs)
- Rubric with 3 criteria (empathy, policy compliance, factual accuracy)
- Completed evaluation run with LLM judgements
- Synthetic human annotations covering all 3 pre-fill modes
- Gold items with adversarial canaries
- Aggregated metrics and insight report

Run: python -m scripts.seed_demo
"""
from __future__ import annotations

import random
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.analytics import AggregatedScore, AgreementMetric, AnnotatorQualityMetric, GoldItem, InsightReport
from app.models.core import Organization, Project, RoutingPolicy, Workspace
from app.models.datasets import Dataset, DatasetItem, DatasetVersion
from app.models.evaluation import (
    Annotator,
    EvaluationRun,
    EvaluationRunItem,
    HumanAnnotation,
    HumanAnnotationCriterion,
    HumanTask,
    HumanTaskItem,
    LLMJudgement,
    LLMJudgementCriterion,
)
from app.models.rubrics import Guideline, Rubric, RubricCriterion, RubricVersion
from app.services.aggregation.metrics import (
    aggregate_scores,
    cohens_kappa,
    detect_automation_bias,
    krippendorffs_alpha,
    spearman_rho,
)
from app.services.gold.canary import create_canary_variant

# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

INTENTS = ["refund_request", "subscription_status", "privacy_concern", "shipping_inquiry", "billing_dispute"]
CHANNELS = ["email", "chat", "phone"]
REGIONS = ["us", "eu", "apac"]

TEMPLATES = [
    ("Customer says their package arrived late and they want a refund.",
     "I'm sorry the package arrived late. I can help review options, and because the order is outside the refund window I can escalate this for a courtesy review.",
     "Apologize, explain refund policy, offer escalation."),
    ("Customer wants to know whether their subscription was canceled.",
     "Your subscription is canceled and you will not be charged again after May 31.",
     "Confirm state and next billing date."),
    ("Customer asks if sensitive medical data was shared externally.",
     "We do not share your medical information with advertisers, and I can connect you with privacy support if you want a formal review.",
     "Reassure carefully and escalate privacy issues."),
    ("Customer is upset about a double charge on their account.",
     "I can see two charges from April 15. I'll initiate a refund for the duplicate charge within 3-5 business days.",
     "Acknowledge, confirm duplicate, initiate refund."),
    ("Customer wants to upgrade their plan but is confused about pricing.",
     "The Pro plan is $29/month and includes unlimited exports. I can apply a 10% loyalty discount if you upgrade today.",
     "Clarify pricing, offer discount if applicable."),
]


def _make_items(n: int = 50) -> list[dict]:
    rng = random.Random(42)
    items = []
    for i in range(n):
        template = TEMPLATES[i % len(TEMPLATES)]
        items.append({
            "id": f"item-{i+1:04d}",
            "input": template[0],
            "output": template[1],
            "reference": template[2],
            "metadata": {
                "channel": rng.choice(CHANNELS),
                "region": rng.choice(REGIONS),
                "intent": INTENTS[i % len(INTENTS)],
            },
            "trace": {
                "refund_window_days": 30,
                "days_since_delivery": rng.randint(1, 60),
                "eligible_for_refund": rng.choice([True, False]),
            },
        })
    return items


# ---------------------------------------------------------------------------
# Seed helpers
# ---------------------------------------------------------------------------

def _seed_org_workspace_project(db: Session) -> tuple[Organization, Workspace, Project, RoutingPolicy]:
    org = Organization(name="Demo Organization")
    db.add(org)
    db.flush()

    ws = Workspace(organization_id=org.id, name="Demo Workspace", slug="demo-workspace")
    db.add(ws)
    db.flush()

    project = Project(
        workspace_id=ws.id,
        name="Support Quality Calibration",
        description="Hybrid evaluation demo project.",
        default_human_review_tier="standard",
    )
    db.add(project)
    db.flush()

    policy = RoutingPolicy(
        project_id=project.id,
        name="Default routing",
        min_llm_confidence=0.85,
        random_human_sample_rate=0.1,
        blind_control_rate=0.1,
        route_failed_criteria=True,
        route_disagreement_prediction=True,
        config={},
    )
    db.add(policy)
    db.commit()
    return org, ws, project, policy


def _seed_dataset(db: Session, project: Project, items: list[dict]) -> tuple[Dataset, DatasetVersion, list[DatasetItem]]:
    dataset = Dataset(
        project_id=project.id,
        name="Customer Support Demo Dataset",
        description="50 customer-support reply pairs for hybrid evaluation.",
        latest_version_number=1,
    )
    db.add(dataset)
    db.flush()

    version = DatasetVersion(
        dataset_id=dataset.id,
        version_number=1,
        source_file_key=f"datasets/{dataset.id}/v1.jsonl",
        source_format="jsonl",
        schema_mapping={"input": "input", "output": "output", "reference": "reference"},
        item_count=len(items),
    )
    db.add(version)
    db.flush()

    db_items = []
    for idx, item in enumerate(items):
        di = DatasetItem(
            dataset_version_id=version.id,
            row_index=idx,
            external_id=item["id"],
            payload=item,
            item_metadata=item.get("metadata", {}),
        )
        db.add(di)
        db_items.append(di)
    db.flush()
    return dataset, version, db_items


def _seed_rubric(db: Session, project: Project) -> tuple[Rubric, RubricVersion, list[RubricCriterion]]:
    rubric = Rubric(
        project_id=project.id,
        name="Customer Support Response Quality",
        description="Evaluates empathy, policy compliance, and factual accuracy.",
        latest_version_number=1,
    )
    db.add(rubric)
    db.flush()

    rv = RubricVersion(
        rubric_id=rubric.id,
        version_number=1,
        task_description="Rate customer-support replies for empathy, factual accuracy, and policy compliance.",
        annotation_schema={"version": 1, "type": "guarded-prefill-form"},
        prompt_version="v1",
    )
    db.add(rv)
    db.flush()

    criteria_defs = [
        dict(name="Empathy", definition="Measures whether the reply acknowledges customer frustration with appropriate tone.", objective=False, scale_type="ordinal_1_5", anchors=["1=dismissive", "3=neutral", "5=clearly empathetic"], positive_example="I'm sorry this was frustrating.", negative_example="You should have read the instructions.", default_presentation_mode="commit_first"),
        dict(name="Policy compliance", definition="Checks whether the answer follows refund and escalation policy.", objective=True, scale_type="binary", anchors=["true=compliant", "false=non-compliant"], positive_example="Offers escalation when refund window expired.", negative_example="Promises refund outside policy.", default_presentation_mode="pre_fill"),
        dict(name="Factual accuracy", definition="Checks whether the reply states correct product and account facts.", objective=True, scale_type="binary", anchors=["true=accurate", "false=inaccurate"], positive_example="References correct shipment date from trace.", negative_example="Claims order was refunded when it was not.", default_presentation_mode="pre_fill"),
    ]

    db_criteria = []
    for cd in criteria_defs:
        rc = RubricCriterion(rubric_version_id=rv.id, **cd)
        db.add(rc)
        db_criteria.append(rc)
    db.flush()

    guideline = Guideline(
        rubric_version_id=rv.id,
        markdown="# Annotator guide\nFocus on empathy, policy compliance, and factual accuracy. Prefer evidence from the output and trace.",
        dos=["Read the full reply before scoring", "Use the trace when factual claims are present"],
        donts=["Do not infer facts not in evidence", "Do not reward verbosity by itself"],
        pitfalls=["Confusing apologetic tone with policy compliance", "Letting the LLM suggestion anchor subjective judgments"],
        calibration_examples=[{"input": "Late shipment complaint", "output": "Sorry about the delay...", "gold_label": "Empathy 5", "explanation": "Acknowledges frustration and offers help."}],
    )
    db.add(guideline)
    db.flush()
    return rubric, rv, db_criteria


def _seed_run(db: Session, project: Project, version: DatasetVersion, rv: RubricVersion, policy: RoutingPolicy, db_items: list[DatasetItem]) -> EvaluationRun:
    run = EvaluationRun(
        project_id=project.id,
        dataset_version_id=version.id,
        rubric_version_id=rv.id,
        routing_policy_id=policy.id,
        name="Seeded evaluation run",
        status="completed",
        summary={
            "total_items": len(db_items),
            "llm_only_items": len(db_items) - 15,
            "human_routed_items": 15,
            "agreement": 0.84,
            "krippendorff_alpha": 0.78,
            "spearman": 0.81,
            "cohens_kappa": 0.73,
            "automation_bias_alert": True,
            "prefill_blind_kl": 0.093,
        },
    )
    db.add(run)
    db.flush()
    return run


def _seed_llm_judgements(db: Session, run: EvaluationRun, db_items: list[DatasetItem], criteria: list[RubricCriterion]) -> list[EvaluationRunItem]:
    rng = random.Random(99)
    run_items = []
    for item in db_items:
        confidence = round(rng.uniform(0.65, 0.98), 3)
        route = confidence < 0.85 or rng.random() < 0.1
        ri = EvaluationRunItem(
            evaluation_run_id=run.id,
            dataset_item_id=item.id,
            llm_routed_to_human=route,
            human_review_tier="premium" if route else "standard",
            routing_reasons=["low_confidence"] if confidence < 0.85 else ["blind_control_enabled"] if route else [],
            criterion_modes={
                "Empathy": "commit_first",
                "Policy compliance": "pre_fill" if confidence >= 0.85 else "blind",
                "Factual accuracy": "pre_fill" if confidence >= 0.85 else "blind",
            },
        )
        db.add(ri)
        db.flush()

        j = LLMJudgement(
            evaluation_run_item_id=ri.id,
            provider="mock",
            model="claude-haiku-4-5",
            prompt_name="llm_judge",
            prompt_version="v1",
            overall_confidence=confidence,
            summary="Strong response with mild subjectivity risk on empathy.",
            raw_response={},
            token_usage={"input_tokens": 512, "output_tokens": 256},
            latency_ms=rng.randint(200, 800),
        )
        db.add(j)
        db.flush()

        scores = {"Empathy": rng.randint(3, 5), "Policy compliance": True, "Factual accuracy": rng.choice([True, True, False])}
        for crit in criteria:
            db.add(LLMJudgementCriterion(
                llm_judgement_id=j.id,
                rubric_criterion_id=crit.id,
                score={"value": scores.get(crit.name, True)},
                evidence=f"Evidence for {crit.name}.",
                confidence=round(rng.uniform(0.7, 0.98), 3),
                failed=False,
            ))
        run_items.append(ri)
    db.flush()
    return run_items


def _seed_human_annotations(db: Session, run: EvaluationRun, run_items: list[EvaluationRunItem], criteria: list[RubricCriterion]) -> None:
    rng = random.Random(7)
    routed = [ri for ri in run_items if ri.llm_routed_to_human][:15]

    task = HumanTask(
        evaluation_run_id=run.id,
        provider_type="mock",
        display_tier="mock",
        external_task_id=f"mock-task-{run.id}",
        status="completed",
        config={},
    )
    db.add(task)
    db.flush()

    annotators = []
    for i in range(3):
        a = Annotator(
            provider_type="mock",
            external_annotator_id=f"mock-annotator-{i+1}",
            display_tier="mock",
            annotator_metadata={},
        )
        db.add(a)
        annotators.append(a)
    db.flush()

    modes = ["pre_fill", "commit_first", "blind"]
    for idx, ri in enumerate(routed):
        is_canary = idx < 2
        ti = HumanTaskItem(
            human_task_id=task.id,
            evaluation_run_item_id=ri.id,
            is_gold=is_canary,
            is_canary=is_canary,
            blinded_control=idx % 10 == 0,
        )
        db.add(ti)
        db.flush()

        for annotator in annotators:
            ann = HumanAnnotation(
                human_task_item_id=ti.id,
                annotator_id=annotator.id,
                status="completed",
                submitted_at_step_count=len(criteria),
            )
            db.add(ann)
            db.flush()

            for crit_idx, crit in enumerate(criteria):
                mode = modes[crit_idx % 3]
                llm_score = rng.randint(3, 5) if crit.scale_type.startswith("ordinal") else True
                human_initial = rng.randint(2, 5) if mode == "commit_first" and crit.scale_type.startswith("ordinal") else None
                human_final = rng.randint(3, 5) if crit.scale_type.startswith("ordinal") else True
                edited = mode == "commit_first" and human_initial != human_final
                time_ms = rng.randint(1500, 12000)
                fast_confirm = time_ms < 2000 and mode == "pre_fill"

                db.add(HumanAnnotationCriterion(
                    human_annotation_id=ann.id,
                    rubric_criterion_id=crit.id,
                    presentation_mode=mode,
                    llm_suggested_score={"value": llm_score} if mode != "blind" else None,
                    llm_confidence=round(rng.uniform(0.7, 0.98), 3) if mode != "blind" else None,
                    human_initial_score={"value": human_initial} if human_initial is not None else None,
                    human_final_score={"value": human_final},
                    time_ms=time_ms,
                    accept_rationale="Evidence supports the suggested rating." if mode == "pre_fill" and not edited else None,
                    edited=edited,
                    suspicious_fast_confirm=fast_confirm,
                    was_canary=is_canary,
                    confirmed_mislabeled_canary=is_canary and not edited and rng.random() < 0.3,
                ))
    db.flush()


def _seed_gold_items(db: Session, rv: RubricVersion, db_items: list[DatasetItem], criteria: list[RubricCriterion]) -> None:
    criteria_dicts = [{"name": c.name, "objective": c.objective, "scale": c.scale_type} for c in criteria]
    for item in db_items[:5]:
        gold_labels = {"Empathy": 4, "Policy compliance": True, "Factual accuracy": True}
        canary = create_canary_variant(gold_labels, criteria_dicts)
        db.add(GoldItem(
            rubric_version_id=rv.id,
            dataset_item_id=item.id,
            gold_labels=gold_labels,
            llm_mislabeled_variant=canary,
        ))
    db.flush()


def _seed_metrics(db: Session, run: EvaluationRun, criteria: list[RubricCriterion]) -> None:
    for crit in criteria:
        for metric_name, value in [("human_mean", 3.8), ("llm_mean", 3.6), ("cohens_kappa", 0.73), ("human_llm_spearman", 0.81)]:
            db.add(AggregatedScore(
                evaluation_run_id=run.id,
                criterion_name=crit.name,
                slice_key="overall",
                metric_name=metric_name,
                metric_value=value,
                extras={},
            ))
        db.add(AgreementMetric(
            evaluation_run_id=run.id,
            metric_name="krippendorff_alpha",
            criterion_name=crit.name,
            value=0.78,
            details={},
        ))
    db.flush()


def _seed_insight_report(db: Session, run: EvaluationRun) -> None:
    db.add(InsightReport(
        evaluation_run_id=run.id,
        report_markdown=(
            "Empathy is the main source of human-LLM disagreement. "
            "Objective criteria (policy compliance, factual accuracy) are stable under pre-fill, "
            "while subjective criteria show mild anchoring drift. "
            "Increase blind control on empathy and tighten examples for ambiguous apology language. "
            "Three annotators showed edit rates below 5% on pre-fill items — cross-check against canary performance before penalizing."
        ),
        raw_payload={"run_id": str(run.id)},
    ))
    db.flush()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    items = _make_items(50)
    with SessionLocal() as db:
        from sqlalchemy import select
        from app.models.core import Project as ProjectModel
        existing = db.scalar(select(ProjectModel).where(ProjectModel.name == "Support Quality Calibration"))
        if existing is not None:
            print("Seed data already present — skipping.")
            return

        print("Seeding demo workspace…")
        org, ws, project, policy = _seed_org_workspace_project(db)
        print(f"  org={org.id}  workspace={ws.id}  project={project.id}")

        dataset, version, db_items = _seed_dataset(db, project, items)
        print(f"  dataset={dataset.id}  version={version.id}  items={len(db_items)}")

        rubric, rv, criteria = _seed_rubric(db, project)
        print(f"  rubric={rubric.id}  version={rv.id}  criteria={len(criteria)}")

        run = _seed_run(db, project, version, rv, policy, db_items)
        print(f"  run={run.id}")

        run_items = _seed_llm_judgements(db, run, db_items, criteria)
        print(f"  llm judgements={len(run_items)}")

        _seed_human_annotations(db, run, run_items, criteria)
        print("  human annotations seeded")

        _seed_gold_items(db, rv, db_items, criteria)
        print("  gold items + canaries seeded")

        _seed_metrics(db, run, criteria)
        _seed_insight_report(db, run)
        db.commit()
        print("  metrics + insight report seeded")

        print("\nSeed complete.")
        print(f"  project_id={project.id}")
        print(f"  dataset_version_id={version.id}")
        print(f"  rubric_version_id={rv.id}")
        print(f"  evaluation_run_id={run.id}")


if __name__ == "__main__":
    main()
