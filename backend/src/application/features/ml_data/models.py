from datetime import date

from pydantic import AwareDatetime
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from application.core.models import IdMixin, TimestampMixin


class SourceState(IdMixin, TimestampMixin, table=True):
    source: str = Field(max_length=64, nullable=False, unique=True, index=True)

    last_ingested_at: AwareDatetime | None = Field(default=None)
    source_updated_at: AwareDatetime | None = Field(default=None)
    row_count: int | None = Field(default=None)


class MrtStage(IdMixin, TimestampMixin, table=True):
    line_prefix: str = Field(max_length=4, index=True)
    station_numbers: list[str] = Field(nullable=False, sa_type=JSONB)
    announced_date: date
    operation_date: date | None = Field(default=None, index=True)


class GetMrtStagesResponse(SQLModel):
    line_prefix: str = Field(max_length=4, index=True)
    station_numbers: list[str] = Field()
    announced_date: date
    operation_date: date | None = Field(default=None, index=True)
