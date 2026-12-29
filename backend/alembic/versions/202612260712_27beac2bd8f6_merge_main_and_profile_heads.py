"""merge main and profile heads

Revision ID: 27beac2bd8f6
Revises: c2bbf0863e2e, 8f27ad2ac6a7
Create Date: 2026-12-26 07:12:53.270547

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "27beac2bd8f6"
down_revision: str | Sequence[str] | None = ("c2bbf0863e2e", "8f27ad2ac6a7")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
