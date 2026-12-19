"""add user profile fields

Revision ID: b7c1f2a9d4e3
Revises: da58f863b5e2

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7c1f2a9d4e3"
down_revision: Union[str, Sequence[str], None] = "da58f863b5e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# All nullable: accounts created before this migration have none of these.
def upgrade() -> None:
    op.add_column("users", sa.Column("first_name", sa.String(50), nullable=True))
    op.add_column("users", sa.Column("last_name", sa.String(50), nullable=True))
    op.add_column("users", sa.Column("target_role", sa.String(100), nullable=True))
    op.add_column("users", sa.Column("experience_level", sa.String(20), nullable=True))


def downgrade() -> None:
    for column in ("experience_level", "target_role", "last_name", "first_name"):
        op.drop_column("users", column)
