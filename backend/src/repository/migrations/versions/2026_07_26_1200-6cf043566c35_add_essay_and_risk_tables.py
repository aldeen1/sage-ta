"""add essay_submission, essay_score, risk_assessment tables

Revision ID: 6cf043566c35
Revises: 60d1844cb5d3
Create Date: 2026-07-26 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "6cf043566c35"
down_revision = "60d1844cb5d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "essay_submission",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("moodle_assignment_id", sa.Integer(), nullable=True),
        sa.Column("moodle_submission_id", sa.Integer(), nullable=True),
        sa.Column("moodle_user_id", sa.Integer(), nullable=True),
        sa.Column("account_id", sa.Integer(), nullable=True),
        sa.Column("essay_text", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "essay_score",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("submission_id", sa.Integer(), nullable=False),
        sa.Column("trait_grammar", sa.Float(), nullable=False),
        sa.Column("trait_organization", sa.Float(), nullable=False),
        sa.Column("trait_coherence", sa.Float(), nullable=False),
        sa.Column("trait_vocabulary", sa.Float(), nullable=False),
        sa.Column("trait_syntactic_complexity", sa.Float(), nullable=False),
        sa.Column("holistic_score", sa.Float(), nullable=False),
        sa.Column("max_score", sa.Float(), nullable=False),
        sa.Column("feedback_text", sa.Text(), nullable=True),
        sa.Column("rubric_version", sa.String(length=32), nullable=False),
        sa.Column("gemini_model", sa.String(length=64), nullable=False),
        sa.Column("raw_response", sa.Text(), nullable=True),
        sa.Column("pushed_to_moodle", sa.Boolean(), nullable=False),
        sa.Column("moodle_push_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["submission_id"], ["essay_submission.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "risk_assessment",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("moodle_user_id", sa.Integer(), nullable=True),
        sa.Column("account_id", sa.Integer(), nullable=True),
        sa.Column("course_id", sa.Integer(), nullable=True),
        sa.Column("features_json", sa.JSON(), nullable=False),
        sa.Column("predicted_label", sa.String(length=16), nullable=False),
        sa.Column("dropout_probability", sa.Float(), nullable=False),
        sa.Column("risk_tier", sa.String(length=16), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("feature_source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("risk_assessment")
    op.drop_table("essay_score")
    op.drop_table("essay_submission")
