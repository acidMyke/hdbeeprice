from typing import Annotated, cast

from fastapi import APIRouter, Query, status

from application.core.api_error import ApiError, ApiErrorCode, api_error_responses
from application.core.database import DatabaseSession, MLDatabaseSession
from application.features.auth.deps import CurrentUser
from application.features.market.models import (
    BlockLookup,
    BlockSearchItem,
    BlockSearchResponse,
    PlaceSearchResponse,
    PostalCode,
    RecentSalesResponse,
    SalesPeriod,
    TransactionHistoryResponse,
)
from application.features.market.service import (
    compare_with_recent_sales,
    get_transaction_history,
    require_block,
    search_places,
    summarize_block,
)
from application.features.ml_data.service import (
    get_common_flat_model_in_block,
    get_flat_types_sold_in_block,
    search_residential_blocks,
)
from application.features.subscription.deps import require_premium

router = APIRouter()


@router.get(
    "/blocks/lookup",
    response_model=BlockLookup,
    responses=api_error_responses(status.HTTP_404_NOT_FOUND),
)
def lookup_block_by_postal_code(
    _user: CurrentUser, ml_session: MLDatabaseSession, postal_code: PostalCode
) -> BlockLookup:
    block = require_block(ml_session, postal_code)
    flat_types = get_flat_types_sold_in_block(ml_session, block)
    return BlockLookup(
        **summarize_block(block, postal_code).model_dump(),
        lease_commence_year=block.lease_commence_year,
        flat_types=flat_types,
        common_flat_models={
            flat_type: flat_model
            for flat_type in flat_types
            if (
                flat_model := get_common_flat_model_in_block(
                    ml_session, block, flat_type
                )
            )
        },
    )


@router.get("/blocks/search", response_model=BlockSearchResponse)
def search_blocks_by_postal_code(
    _user: CurrentUser,
    ml_session: MLDatabaseSession,
    q: Annotated[str, Query(pattern=r"^[0-9]{2,6}$")],
    limit: Annotated[int, Query(ge=1, le=20)] = 10,
) -> BlockSearchResponse:
    blocks = search_residential_blocks(ml_session, q, limit + 1)
    return BlockSearchResponse(
        items=[
            BlockSearchItem(
                **summarize_block(block, cast(str, block.postal_code)).model_dump()
            )
            for block in blocks[:limit]
        ],
        has_more=len(blocks) > limit,
    )


@router.get("/places/search", response_model=PlaceSearchResponse)
def search_blocks_and_streets(
    _user: CurrentUser,
    ml_session: MLDatabaseSession,
    q: Annotated[str, Query(min_length=2, max_length=64)],
    limit: Annotated[int, Query(ge=1, le=20)] = 10,
) -> PlaceSearchResponse:
    return search_places(ml_session, q, limit)


@router.get("/recent-sales", response_model=RecentSalesResponse)
def read_recent_sales(
    _user: CurrentUser,
    ml_session: MLDatabaseSession,
    town: str,
    flat_type: str,
    estimated_price: Annotated[int, Query(gt=0)],
) -> RecentSalesResponse:
    return compare_with_recent_sales(ml_session, town, flat_type, estimated_price)


FREE_PERIODS = frozenset({SalesPeriod.SIX_MONTHS})


@router.get(
    "/transactions",
    response_model=TransactionHistoryResponse,
    responses=api_error_responses(
        status.HTTP_403_FORBIDDEN,
        status.HTTP_404_NOT_FOUND,
        status.HTTP_422_UNPROCESSABLE_CONTENT,
    ),
)
def read_transaction_history(
    db: DatabaseSession,
    user: CurrentUser,
    ml_session: MLDatabaseSession,
    period: SalesPeriod = SalesPeriod.SIX_MONTHS,
    postal_code: PostalCode | None = None,
    street: str | None = None,
    block: str | None = None,
    flat_type: str | None = None,
) -> TransactionHistoryResponse:
    if period not in FREE_PERIODS:
        require_premium(db, user)

    # Same as norm_street and norm_block in ml.ingest.plexp
    street = " ".join((street or "").upper().split())
    block = (block or "").strip().upper().lstrip("0") or None

    if bool(postal_code) == bool(street) or (postal_code and block):
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.PLACE_REQUIRED,
            "Enter either a postal code, or a street with or without a block",
        )

    if postal_code is not None:
        found = require_block(ml_session, postal_code)
        street = found.street_norm
        block = found.block_norm

    return get_transaction_history(ml_session, street, block, period, flat_type)
