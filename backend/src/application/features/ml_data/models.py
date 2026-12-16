from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from geoalchemy2 import Geography
from pydantic import AwareDatetime, ConfigDict
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from application.core.models import (
    IdMixin,
    MlIdMixin,
    MlTimestampMixin,
    SpatialElement,
    TimestampMixin,
)


class SourceState(IdMixin, TimestampMixin, table=True):
    source: str = Field(max_length=64, nullable=False, unique=True, index=True)

    last_ingested_at: AwareDatetime | None = Field(default=None)
    source_updated_at: AwareDatetime | None = Field(default=None)
    row_count: int | None = Field(default=None)


class RawRecordMixin(MlIdMixin, MlTimestampMixin):
    source: str = Field(max_length=64, index=True)
    source_dataset_id: str = Field(max_length=64, index=True)
    row_checksum: str = Field(max_length=64, index=True)
    source_updated_at: AwareDatetime | None = Field(default=None)
    ingested_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(sa_type=JSONB, nullable=False)


class RawHDBResaleTransaction(RawRecordMixin):
    transaction_month: date = Field(index=True)
    town: str = Field(index=True)
    flat_type: str
    block: str = Field(index=True)
    street_name: str
    storey_range: str
    floor_area_sqm: Decimal = Field(max_digits=8, decimal_places=2, nullable=False)
    flat_model: str
    lease_commence_date: int
    remaining_lease: str | None = Field(default=None)
    resale_price: Decimal = Field(max_digits=14, decimal_places=2, nullable=False)


class RawHDBExistingBuilding(RawRecordMixin):
    model_config = ConfigDict(arbitrary_types_allowed=True)  # type: ignore[assignment]

    blk_no: str = Field(index=True)
    st_cod: str = Field(index=True)
    postal_code: str | None = Field(default=None, index=True)
    latitude: float
    longitude: float
    location: SpatialElement = Field(
        sa_type=Geography(
            geometry_type="POINT",
            srid=4326,
            spatial_index=False,
        )
    )
    object_id: int | None = Field(default=None)
    entity_id: int | None = Field(default=None)


class RawHDBPropertyInformation(RawRecordMixin):
    blk_no: str = Field(index=True)
    street: str = Field(index=True)
    max_floor_lvl: int | None = Field(default=None)
    year_completed: int | None = Field(default=None)
    total_dwelling_units: int | None = Field(default=None)
    bldg_contract_town: str | None = Field(default=None)
    residential: bool | None = Field(default=None)
    commercial: bool | None = Field(default=None)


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


class PointOfInterest(IdMixin, TimestampMixin, table=True):
    name: str = Field(max_length=64)
    category: str | None = Field(default=None, max_length=32, index=True)
    latitude: float
    longitude: float


class GetPoisResponse(SQLModel):
    name: str = Field(max_length=64)
    category: str | None = Field(default=None, max_length=32)
    latitude: float
    longitude: float
