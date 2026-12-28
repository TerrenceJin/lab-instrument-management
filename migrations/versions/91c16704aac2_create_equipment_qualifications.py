"""create equipment qualifications

Revision ID: 91c16704aac2
Revises: 8fb6b5175add
Create Date: 2026-12-09 19:38:50.405252

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '91c16704aac2'
down_revision: Union[str, Sequence[str], None] = '8fb6b5175add'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "equipment_qualifications",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("equipment_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["equipment_id"], ["equipment.id"]),
        sa.PrimaryKeyConstraint("user_id", "equipment_id"),
    )


def downgrade() -> None:
    op.drop_table("equipment_qualifications")