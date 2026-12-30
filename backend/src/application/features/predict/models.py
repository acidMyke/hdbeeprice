from datetime import date
from enum import StrEnum
from uuid import UUID

from pydantic import AwareDatetime
from sqlmodel import SQLModel

from application.features.market.models import BlockSummary, PostalCode


class FlatModelSource(StrEnum):
    INPUT = "input"
    BLOCK_SALES = "block_sales"
    TOWN_SALES = "town_sales"


class LeaseCommenceYearSource(StrEnum):
    INPUT = "input"
    BLOCK = "block"


class EstimateWarningCode(StrEnum):
    FLAT_MODEL_ASSUMED = "flat_model_assumed"
    FLAT_TYPE_NOT_SOLD_IN_BLOCK = "flat_type_not_sold_in_block"
    FLOOR_AREA_UNUSUAL = "floor_area_unusual"


class EstimateRequest(SQLModel):
    postal_code: PostalCode
    flat_type: str
    floor_area_sqm: float
    storey_range: str
    flat_model: str | None = None  # null: taken from past sales
    lease_commence_year: int | None = None  # null: the block's


class ResolvedInputs(SQLModel):
    postal_code: str
    flat_type: str
    flat_model: str
    flat_model_source: FlatModelSource
    floor_area_sqm: float
    storey_range: str
    lease_commence_year: int
    lease_commence_year_source: LeaseCommenceYearSource


class AccuracySummary(SQLModel):
    within_10pct: float  # fraction, 0 to 1
    flats_in_10: int
    test_year: int
    test_rows: int


class ModelSummary(SQLModel):
    id: UUID
    trained_to_month: date
    accuracy: AccuracySummary


class EstimateWarning(SQLModel):
    code: EstimateWarningCode
    message: str


class EstimateResponse(SQLModel):
    estimated_price: int
    price_per_sqm: int
    remaining_lease_years: float
    valuation_month: date
    estimated_at: AwareDatetime
    inputs: ResolvedInputs
    block: BlockSummary
    model: ModelSummary
    data_updated_at: AwareDatetime | None
    warnings: list[EstimateWarning]


class FloorAreaLimits(SQLModel):
    min: float
    max: float


class LeaseCommenceYearLimits(SQLModel):
    min: int
    max: int


class EstimateOptions(SQLModel):
    flat_types: list[str]
    flat_models: list[str]
    storey_ranges: list[str]  # lowest first
    floor_area_sqm: FloorAreaLimits
    lease_commence_year: LeaseCommenceYearLimits
    model: ModelSummary
