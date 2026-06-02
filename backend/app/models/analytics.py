from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin


class GoldItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "gold_items"

    rubric_version_id: Mapped[str] = mapped_column(ForeignKey("rubric_versions.id"), nullable=False)
    dataset_item_id: Mapped[str] = mapped_column(ForeignKey("dataset_items.id"), nullable=False)
    gold_labels: Mapped[dict] = mapped_column(JSONB, nullable=False)
    llm_mislabeled_variant: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class AggregatedScore(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "aggregated_scores"

    evaluation_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), nullable=False)
    criterion_name: Mapped[str] = mapped_column(String(255), nullable=False)
    slice_key: Mapped[str] = mapped_column(String(255), nullable=False, default="overall")
    metric_name: Mapped[str] = mapped_column(String(128), nullable=False)
    metric_value: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    extras: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class AgreementMetric(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "agreement_metrics"

    evaluation_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(128), nullable=False)
    criterion_name: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class DriftAlert(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "drift_alerts"

    evaluation_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), nullable=False)
    criterion_name: Mapped[str] = mapped_column(String(255), nullable=False)
    kl_divergence: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    threshold: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    blind_rate_adjustment: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class AnnotatorQualityMetric(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "annotator_quality_metrics"

    annotator_id: Mapped[str] = mapped_column(ForeignKey("annotators.id"), nullable=False)
    evaluation_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), nullable=False)
    edit_rate: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    canary_failure_rate: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    flagged_for_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class InsightReport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "insight_reports"

    evaluation_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), nullable=False)
    report_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class UsageLedger(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "usage_ledger"

    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[str] = mapped_column(String(64), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cache_read_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cache_write_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    estimated_cost_usd: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    usage_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class ExportJob(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "export_jobs"

    evaluation_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), nullable=False)
    export_format: Mapped[str] = mapped_column(String(32), nullable=False)
    object_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    export_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
