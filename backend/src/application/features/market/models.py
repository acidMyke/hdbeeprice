from enum import StrEnum
from typing import Annotated

from pydantic import StringConstraints
from sqlmodel import SQLModel

PostalCode = Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$")]


class BlockSummary(SQLModel):
    id: str
    postal_code: str
    block: str
    street_name: str
    town: str
    latitude: float | None
    longitude: float | None
    max_floor_lvl: int | None


class BlockLookup(BlockSummary):
    lease_commence_year: int | None
    flat_types: list[str]
    common_flat_models: dict[str, str]


class BlockSearchItem(SQLModel):
    postal_code: str
    block: str
    street_name: str
    town: str


class BlockSearchResponse(SQLModel):
    items: list[BlockSearchItem]
    has_more: bool


class PlaceSearchItem(SQLModel):
    street_name: str
    town: str
    block: str | None = None
    postal_code: str | None = None


class PlaceSearchResponse(SQLModel):
    items: list[PlaceSearchItem]
    has_more: bool


class SalesPeriod(StrEnum):
    SIX_MONTHS = "6m"
    ONE_YEAR = "1y"
    TWO_YEARS = "2y"


class Sale(SQLModel):
    id: str
    month: str
    block: str
    street_name: str
    flat_type: str
    storey_range: str
    floor_area_sqm: float
    resale_price: float


class RecentSalesResponse(SQLModel):
    from_month: str
    median_price: int | None
    difference: int | None
    difference_percent: float | None
    sales: list[Sale]


class SalesSummary(SQLModel):
    sale_count: int
    median_price: int | None
    lowest_price: int | None
    highest_price: int | None


class MonthlyMedian(SQLModel):
    month: str
    median_price: int | None
    sale_count: int


class TransactionHistoryResponse(SQLModel):
    street_name: str
    block: str | None
    from_month: str
    flat_types: list[str]
    summary: SalesSummary
    months: list[MonthlyMedian]
    sales: list[Sale]
