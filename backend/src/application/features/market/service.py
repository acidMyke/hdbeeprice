import re
from collections import defaultdict
from statistics import median

from fastapi import status
from sqlmodel import Session

from application.core.api_error import ApiError, ApiErrorCode
from application.features.market.models import (
    BlockSummary,
    MonthlyMedian,
    PlaceSearchItem,
    PlaceSearchResponse,
    RecentSalesResponse,
    Sale,
    SalesPeriod,
    SalesSummary,
    TransactionHistoryResponse,
)
from application.features.ml_data.models import IngestedHdbBlock, IngestedHdbResale
from application.features.ml_data.service import (
    get_hdb_block_by_postal_code,
    get_recent_months,
    get_recent_sales,
    get_sales_at,
    search_blocks_by_number,
    search_streets,
)

# Free users see this page too, so it cannot be longer than their period
RECENT_SALES_MONTHS = 6
PERIOD_MONTHS = {
    SalesPeriod.SIX_MONTHS: 6,
    SalesPeriod.ONE_YEAR: 12,
    SalesPeriod.TWO_YEARS: 24,
}

_BLOCK_NUMBER_PATTERN = re.compile(r"\d+[A-Z]*")


def summarize_block(block: IngestedHdbBlock, postal_code: str) -> BlockSummary:
    return BlockSummary(
        id=block.id,
        postal_code=postal_code,
        block=block.block_norm,
        street_name=block.street_norm,
        town=block.town,
        latitude=block.latitude,
        longitude=block.longitude,
        max_floor_lvl=block.max_floor_lvl,
    )


def require_block(ml_db: Session, postal_code: str) -> IngestedHdbBlock:
    block = get_hdb_block_by_postal_code(ml_db, postal_code)
    if block is None:
        raise ApiError(
            status.HTTP_404_NOT_FOUND,
            ApiErrorCode.POSTAL_CODE_NOT_FOUND,
            "There is no HDB block with this postal code",
            "postal_code",
        )
    return block


def search_places(ml_db: Session, query: str, limit: int) -> PlaceSearchResponse:
    words = re.sub(r"['\u2019]", "", query.upper()).replace(",", " ").split()
    if len(words) > 1 and words[0] in ("BLK", "BLOCK"):
        words = words[1:]
    if not words:
        return PlaceSearchResponse(items=[], has_more=False)

    if _BLOCK_NUMBER_PATTERN.fullmatch(words[0]):
        blocks = search_blocks_by_number(ml_db, words[0], words[1:], limit + 1)
        items = [
            PlaceSearchItem(
                street_name=block.street_norm,
                town=block.town,
                block=block.block_norm,
                postal_code=block.postal_code,
            )
            for block in blocks
        ]
    else:
        items = [
            PlaceSearchItem(street_name=street, town=town)
            for street, town in search_streets(ml_db, words, limit + 1)
        ]
    return PlaceSearchResponse(items=items[:limit], has_more=len(items) > limit)


def _to_sale(row: IngestedHdbResale) -> Sale:
    return Sale(
        id=row.id,
        month=row.month,
        block=row.block_norm,
        street_name=row.street_norm,
        flat_type=row.flat_type,
        storey_range=row.storey_range,
        floor_area_sqm=row.floor_area_sqm,
        resale_price=row.resale_price,
    )


def compare_with_recent_sales(
    ml_db: Session, town: str, flat_type: str, estimated_price: int
) -> RecentSalesResponse:
    from_month = get_recent_months(RECENT_SALES_MONTHS)[0]
    rows = get_recent_sales(ml_db, town, flat_type, from_month)
    if not rows:
        return RecentSalesResponse(
            from_month=from_month,
            median_price=None,
            difference=None,
            difference_percent=None,
            sales=[],
        )

    median_price = round(median(row.resale_price for row in rows))
    difference = estimated_price - median_price
    return RecentSalesResponse(
        from_month=from_month,
        median_price=median_price,
        difference=difference,
        difference_percent=round(difference / median_price * 100, 1),
        sales=[_to_sale(row) for row in rows],
    )


def _round_median(prices: list[float]) -> int | None:
    return round(median(prices)) if prices else None


def get_transaction_history(
    ml_db: Session,
    street: str,
    block: str | None,
    period: SalesPeriod,
    flat_type: str | None = None,
) -> TransactionHistoryResponse:
    months = get_recent_months(PERIOD_MONTHS[period])
    all_rows = get_sales_at(ml_db, street, block, months[0])
    rows = [row for row in all_rows if flat_type in (None, row.flat_type)]

    prices: list[float] = []
    flat_types: set[str] = set()
    prices_by_month: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        prices.append(row.resale_price)
        flat_types.add(row.flat_type)
        prices_by_month[row.month].append(row.resale_price)

    summary = SalesSummary(
        sale_count=len(prices),
        median_price=_round_median(prices),
        lowest_price=round(min(prices)) if prices else None,
        highest_price=round(max(prices)) if prices else None,
    )

    return TransactionHistoryResponse(
        street_name=street,
        block=block,
        from_month=months[0],
        flat_types=sorted(flat_types),
        summary=summary,
        months=[
            MonthlyMedian(
                month=month,
                median_price=_round_median(prices_by_month[month]),
                sale_count=len(prices_by_month[month]),
            )
            for month in months
        ],
        sales=[_to_sale(row) for row in rows],
    )
