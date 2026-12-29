from datetime import date
from uuid import UUID

from pydantic import AwareDatetime
from sqlmodel import SQLModel


class TrainedModelSummary(SQLModel):
    id: UUID
    created_at: AwareDatetime
    trained_to_month: date | None
    within_10pct: float | None
    test_rows: int | None
    reference_file_count: int
    is_published: bool


class PublishModelResponse(SQLModel):
    published: TrainedModelSummary
    replaced: TrainedModelSummary | None
