"""merge main and ml heads

Revision ID: 34ca87452516
Revises: 417c1b3775e1, f5d273960f25
Create Date: 2026-12-12 16:07:21.140004

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "34ca87452516"
down_revision: str | Sequence[str] | None = ("417c1b3775e1", "f5d273960f25")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
