from statistics import median

from sqlmodel import Session

from application.features.market.models import (
    BlockSummary,
    RecentSalesResponse,
    Sale,
)
from application.features.ml_data.models import IngestedHdbBlock, IngestedHdbResale
from application.features.ml_data.service import (
    get_recent_months,
    get_recent_sales,
)

# Free users see this page too, so it cannot be longer than their period
RECENT_SALES_MONTHS = 6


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
