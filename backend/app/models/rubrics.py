from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin


class Rubric(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "rubrics"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    latest_version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class RubricVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "rubric_versions"

    rubric_id: Mapped[str] = mapped_column(ForeignKey("rubrics.id"), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    annotation_schema: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    prompt_version: Mapped[str] = mapped_column(String(64), nullable=False, default="v1")


class RubricCriterion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "rubric_criteria"

    rubric_version_id: Mapped[str] = mapped_column(ForeignKey("rubric_versions.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    objective: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    scale_type: Mapped[str] = mapped_column(String(32), nullable=False)
    anchors: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    positive_example: Mapped[str] = mapped_column(Text, nullable=False)
    negative_example: Mapped[str] = mapped_column(Text, nullable=False)
    default_presentation_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    prefill_min_confidence: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False, default=0.85)
    blind_control_rate: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False, default=0.1)
    drift_kl_threshold: Mapped[float] = mapped_column(Numeric(6, 4), nullable=False, default=0.05)
    config: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class Guideline(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "guidelines"

    rubric_version_id: Mapped[str] = mapped_column(ForeignKey("rubric_versions.id"), nullable=False)
    markdown: Mapped[str] = mapped_column(Text, nullable=False)
    dos: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    donts: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    pitfalls: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    calibration_examples: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)


class RubricTemplate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "rubric_templates"

    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    rubric_version_id: Mapped[str] = mapped_column(ForeignKey("rubric_versions.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
