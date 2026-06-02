"""Add platform entities.

Revision ID: 0002_platform_entities
Revises: 0001_initial_schema
Create Date: 2026-04-18 00:30:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0002_platform_entities'
down_revision = '0001_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'datasets',
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('latest_version_number', sa.Integer(), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'dataset_versions',
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('source_file_key', sa.String(length=512), nullable=False),
        sa.Column('source_format', sa.String(length=32), nullable=False),
        sa.Column('schema_mapping', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('item_count', sa.Integer(), nullable=False),
        sa.Column('parent_version_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_demo', sa.Boolean(), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id']),
        sa.ForeignKeyConstraint(['parent_version_id'], ['dataset_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'dataset_items',
        sa.Column('dataset_version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('row_index', sa.Integer(), nullable=False),
        sa.Column('external_id', sa.String(length=255), nullable=True),
        sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['dataset_version_id'], ['dataset_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'rubrics',
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('latest_version_number', sa.Integer(), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'rubric_versions',
        sa.Column('rubric_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('task_description', sa.Text(), nullable=False),
        sa.Column('annotation_schema', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('prompt_version', sa.String(length=64), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['rubric_id'], ['rubrics.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'rubric_criteria',
        sa.Column('rubric_version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('definition', sa.Text(), nullable=False),
        sa.Column('objective', sa.Boolean(), nullable=False),
        sa.Column('scale_type', sa.String(length=32), nullable=False),
        sa.Column('anchors', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('positive_example', sa.Text(), nullable=False),
        sa.Column('negative_example', sa.Text(), nullable=False),
        sa.Column('default_presentation_mode', sa.String(length=32), nullable=False),
        sa.Column('prefill_min_confidence', sa.Numeric(4, 3), nullable=False),
        sa.Column('blind_control_rate', sa.Numeric(4, 3), nullable=False),
        sa.Column('drift_kl_threshold', sa.Numeric(6, 4), nullable=False),
        sa.Column('config', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['rubric_version_id'], ['rubric_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'guidelines',
        sa.Column('rubric_version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('markdown', sa.Text(), nullable=False),
        sa.Column('dos', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('donts', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('pitfalls', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('calibration_examples', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['rubric_version_id'], ['rubric_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'evaluation_runs',
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('dataset_version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('rubric_version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('routing_policy_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('summary', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['dataset_version_id'], ['dataset_versions.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.ForeignKeyConstraint(['routing_policy_id'], ['routing_policies.id']),
        sa.ForeignKeyConstraint(['rubric_version_id'], ['rubric_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'evaluation_run_items',
        sa.Column('evaluation_run_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('dataset_item_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('llm_routed_to_human', sa.Boolean(), nullable=False),
        sa.Column('human_review_tier', sa.String(length=32), nullable=False),
        sa.Column('routing_reasons', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('criterion_modes', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('disagreement_prediction_score', sa.Numeric(5, 4), nullable=True),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['dataset_item_id'], ['dataset_items.id']),
        sa.ForeignKeyConstraint(['evaluation_run_id'], ['evaluation_runs.id']),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('evaluation_run_items')
    op.drop_table('evaluation_runs')
    op.drop_table('guidelines')
    op.drop_table('rubric_criteria')
    op.drop_table('rubric_versions')
    op.drop_table('rubrics')
    op.drop_table('dataset_items')
    op.drop_table('dataset_versions')
    op.drop_table('datasets')
