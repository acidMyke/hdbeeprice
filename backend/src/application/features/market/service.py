import re
from statistics import median

from sqlmodel import Session

from application.features.market.models import (
    BlockSummary,
    PlaceSearchItem,
    PlaceSearchResponse,
    RecentSalesResponse,
    Sale,
)
from application.features.ml_data.models import IngestedHdbBlock, IngestedHdbResale
from application.features.ml_data.service import (
    get_recent_months,
    get_recent_sales,
    search_blocks_by_number,
    search_streets,
)

# Free users see this page too, so it cannot be longer than their period
RECENT_SALES_MONTHS = 6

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
