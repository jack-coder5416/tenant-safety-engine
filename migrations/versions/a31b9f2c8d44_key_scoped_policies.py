"""scope safety policies to API keys

Revision ID: a31b9f2c8d44
Revises: 7f4d444a1d23
Create Date: 2026-10-06 18:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "a31b9f2c8d44"
down_revision = "7f4d444a1d23"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("tenant_policies") as batch_op:
        batch_op.add_column(sa.Column("api_key_id", sa.Uuid(), nullable=True))
        batch_op.create_foreign_key(
            "fk_tenant_policies_api_key_id_api_keys",
            "api_keys",
            ["api_key_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_index("ix_tenant_policies_api_key_id", ["api_key_id"])
        batch_op.drop_constraint("uq_tenant_policy_version", type_="unique")
        batch_op.create_unique_constraint(
            "uq_tenant_key_policy_version", ["tenant_id", "api_key_id", "version"]
        )


def downgrade() -> None:
    with op.batch_alter_table("tenant_policies") as batch_op:
        batch_op.drop_constraint("uq_tenant_key_policy_version", type_="unique")
        batch_op.create_unique_constraint(
            "uq_tenant_policy_version", ["tenant_id", "version"]
        )
        batch_op.drop_index("ix_tenant_policies_api_key_id")
        batch_op.drop_constraint("fk_tenant_policies_api_key_id_api_keys", type_="foreignkey")
        batch_op.drop_column("api_key_id")