"""api key audit and global unique id.

Revision ID: 7f4d444a1d23
Revises: 35f18137cb15
Create Date: 2026-10-06 15:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "7f4d444a1d23"
down_revision = "35f18137cb15"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("api_keys") as batch_op:
        batch_op.drop_constraint("uq_api_key_key_id", type_="unique")
        batch_op.create_unique_constraint("uq_api_key_key_id", ["key_id"])


def downgrade() -> None:
    with op.batch_alter_table("api_keys") as batch_op:
        batch_op.drop_constraint("uq_api_key_key_id", type_="unique")
        batch_op.create_unique_constraint("uq_api_key_key_id", ["tenant_id", "key_id"])
    op.drop_column("api_keys", "created_by")
