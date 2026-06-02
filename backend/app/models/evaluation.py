from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin


class EvaluationRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "evaluation_runs"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False)
    dataset_version_id: Mapped[str] = mapped_column(ForeignKey("dataset_versions.id"), nullable=False)
    rubric_version_id: Mapped[str] = mapped_column(ForeignKey("rubric_versions.id"), nullable=False)
    routing_policy_id: Mapped[str] = mapped_column(ForeignKey("routing_policies.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    summary: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class EvaluationRunItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "evaluation_run_items"

    evaluation_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), nullable=False)
    dataset_item_id: Mapped[str] = mapped_column(ForeignKey("dataset_items.id"), nullable=False)
    llm_routed_to_human: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    human_review_tier: Mapped[str] = mapped_column(String(32), nullable=False, default="standard")
    routing_reasons: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    criterion_modes: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    disagreement_prediction_score: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)


class LLMJudgement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "llm_judgements"

    evaluation_run_item_id: Mapped[str] = mapped_column(ForeignKey("evaluation_run_items.id"), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model: Mapped[str] = mapped_column(String(128), nullable=False)
    prompt_name: Mapped[str] = mapped_column(String(128), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(64), nullable=False)
    overall_confidence: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    raw_response: Mapped[dict] = mapped_column(JSONB, nullable=False)
    token_usage: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class LLMJudgementCriterion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "llm_judgement_criteria"

    llm_judgement_id: Mapped[str] = mapped_column(ForeignKey("llm_judgements.id"), nullable=False)
    rubric_criterion_id: Mapped[str] = mapped_column(ForeignKey("rubric_criteria.id"), nullable=False)
    score: Mapped[dict] = mapped_column(JSONB, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False)
    failed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class HumanTask(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "human_tasks"

    evaluation_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(64), nullable=False)
    display_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    external_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    config: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class HumanTaskItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "human_task_items"

    human_task_id: Mapped[str] = mapped_column(ForeignKey("human_tasks.id"), nullable=False)
    evaluation_run_item_id: Mapped[str] = mapped_column(ForeignKey("evaluation_run_items.id"), nullable=False)
    is_gold: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_canary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    blinded_control: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Annotator(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "annotators"

    provider_type: Mapped[str] = mapped_column(String(64), nullable=False)
    external_annotator_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    display_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    annotator_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class HumanAnnotation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "human_annotations"

    human_task_item_id: Mapped[str] = mapped_column(ForeignKey("human_task_items.id"), nullable=False)
    annotator_id: Mapped[str] = mapped_column(ForeignKey("annotators.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    submitted_at_step_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class HumanAnnotationCriterion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "human_annotation_criteria"

    human_annotation_id: Mapped[str] = mapped_column(ForeignKey("human_annotations.id"), nullable=False)
    rubric_criterion_id: Mapped[str] = mapped_column(ForeignKey("rubric_criteria.id"), nullable=False)
    presentation_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    llm_suggested_score: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    llm_confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    human_initial_score: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    human_final_score: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    time_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    accept_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    suspicious_fast_confirm: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    was_canary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    confirmed_mislabeled_canary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
