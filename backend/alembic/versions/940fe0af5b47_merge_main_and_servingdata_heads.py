"""merge main and servingdata heads

Revision ID: 940fe0af5b47
Revises: b7e41c2a9d35, 8f27ad2ac6a7
Create Date: 2026-12-26 07:07:16.980567

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "940fe0af5b47"
down_revision: str | Sequence[str] | None = ("b7e41c2a9d35", "8f27ad2ac6a7")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
