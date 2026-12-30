"""merge import status and developer token heads

Revision ID: 400684d78f0e
Revises: 767440b05c8d, 5bc4599992b6
Create Date: 2026-12-30 03:51:47.070242

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "400684d78f0e"
down_revision: str | Sequence[str] | None = ("767440b05c8d", "5bc4599992b6")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
