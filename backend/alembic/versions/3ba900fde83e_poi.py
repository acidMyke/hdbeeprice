"""poi

Revision ID: 3ba900fde83e
Revises: 8d65f0190699
Create Date: 2026-12-16 14:16:26.722359

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

from application.features.ml_data.seed import get_poi_seed_data

# revision identifiers, used by Alembic.
revision: str = "3ba900fde83e"
down_revision: str | Sequence[str] | None = "8d65f0190699"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    poi_table = op.create_table(
        "pointofinterest",
        sa.Column("created_at", sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.Column("updated_at", sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(length=64), nullable=False),
        sa.Column(
            "category", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=True
        ),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_pointofinterest_category"),
        "pointofinterest",
        ["category"],
        unique=False,
    )

    columns = set(poi_table.columns.keys())
    poi_data_seed = [
        {k: v for k, v in item.model_dump().items() if k in columns}
        for item in get_poi_seed_data()
    ]
    op.bulk_insert(poi_table, poi_data_seed)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_pointofinterest_category"), table_name="pointofinterest")
    op.drop_table("pointofinterest")
