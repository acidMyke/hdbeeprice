from typing import Annotated, cast

from fastapi import APIRouter, Query, status

from application.core.api_error import ApiError, ApiErrorCode, api_error_responses
from application.core.database import MLDatabaseSession
from application.features.auth.deps import CurrentUser
from application.features.market.models import (
    BlockLookup,
    BlockSearchItem,
    BlockSearchResponse,
    PlaceSearchResponse,
    PostalCode,
    RecentSalesResponse,
)
from application.features.market.service import (
    compare_with_recent_sales,
    search_places,
    summarize_block,
)
from application.features.ml_data.service import (
    get_common_flat_model_in_block,
    get_flat_types_sold_in_block,
    get_hdb_block_by_postal_code,
    search_residential_blocks,
)

router = APIRouter()


@router.get(
    "/blocks/lookup",
    response_model=BlockLookup,
    responses=api_error_responses(status.HTTP_404_NOT_FOUND),
)
def lookup_block_by_postal_code(
    _user: CurrentUser, ml_session: MLDatabaseSession, postal_code: PostalCode
) -> BlockLookup:
    block = get_hdb_block_by_postal_code(ml_session, postal_code)
    if block is None:
        raise ApiError(
            status.HTTP_404_NOT_FOUND,
            ApiErrorCode.POSTAL_CODE_NOT_FOUND,
            "There is no HDB block with this postal code",
            "postal_code",
        )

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
