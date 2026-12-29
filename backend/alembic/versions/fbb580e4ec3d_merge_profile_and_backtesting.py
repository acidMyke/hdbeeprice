"""merge profile-and-backtesting

Revision ID: fbb580e4ec3d
Revises: 0a0a55b6fcea, 4fc5132ccc85
Create Date: 2026-12-29 02:00:03.498058

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "fbb580e4ec3d"
down_revision: str | Sequence[str] | None = ("0a0a55b6fcea", "4fc5132ccc85")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
