"""add missing user id to schedule entries

Revision ID: e29cc7079f94
Revises: 0d35282e5c99
Create Date: 2026-12-09 15:43:02.319753

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e29cc7079f94'
down_revision: Union[str, Sequence[str], None] = '0d35282e5c99'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "schedule_entries",
        sa.Column("user_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_schedule_entries_user_id",
        "schedule_entries",
        "users",
        ["user_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_schedule_entries_user_id",
        "schedule_entries",
        type_="foreignkey",
    )
    op.drop_column("schedule_entries", "user_id")
