"""Add pg_trgm extension creation while migration

Revision ID: f8685735ae9b
Revises: a688a003547e
Create Date: 2026-12-11 15:42:29.623045

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f8685735ae9b'
down_revision: Union[str, Sequence[str], None] = 'a688a003547e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")


def downgrade() -> None:
    """Downgrade schema."""
    pass
