"""add step title

Revision ID: a3c9e1f4b2d7
Revises: 6b43d1e54fe0
Create Date: 2026-12-09 21:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a3c9e1f4b2d7'
down_revision: Union[str, Sequence[str], None] = '6b43d1e54fe0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('steps', sa.Column('title', sa.String(length=120), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('steps', 'title')
