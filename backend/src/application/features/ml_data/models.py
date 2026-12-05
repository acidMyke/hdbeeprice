from pydantic import AwareDatetime
from sqlmodel import Field

from application.core.models import IdMixin, TimestampMixin


class SourceState(IdMixin, TimestampMixin, table=True):
    source: str = Field(max_length=64, nullable=False, unique=True, index=True)

    last_ingested_at: AwareDatetime | None = Field(default=None)
    source_updated_at: AwareDatetime | None = Field(default=None)
    row_count: int | None = Field(default=None)
