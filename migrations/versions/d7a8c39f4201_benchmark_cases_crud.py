"""add configurable benchmark cases

Revision ID: d7a8c39f4201
Revises: c4e7b2a8d610
Create Date: 2026-12-25 20:20:00.000000
"""

import sqlalchemy as sa
from alembic import op


revision = "d7a8c39f4201"
down_revision = "c4e7b2a8d610"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "benchmark_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("expected_decision", sa.String(length=32), nullable=False),
        sa.Column("source", sa.String(length=160), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_benchmark_case_name"),
    )


def downgrade() -> None:
    op.drop_table("benchmark_cases")
