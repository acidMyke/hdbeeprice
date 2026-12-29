"""merge subscription and mldataingest heads

Revision ID: c2bbf0863e2e
Revises: 15ae72a83460, 9785a4aec23f
Create Date: 2026-12-26 00:21:17.825895

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "c2bbf0863e2e"
down_revision: str | Sequence[str] | None = ("15ae72a83460", "9785a4aec23f")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
