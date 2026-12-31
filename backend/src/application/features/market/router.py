from fastapi import APIRouter, status

from application.core.api_error import ApiError, ApiErrorCode, api_error_responses
from application.core.database import MLDatabaseSession
from application.features.auth.deps import CurrentUser
from application.features.market.models import BlockLookup, PostalCode
from application.features.market.service import summarize_block
from application.features.ml_data.service import (
    get_flat_types_sold_in_block,
    get_hdb_block_by_postal_code,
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

    return BlockLookup(
        **summarize_block(block, postal_code).model_dump(),
        lease_commence_year=block.lease_commence_year,
        flat_types=get_flat_types_sold_in_block(ml_session, block),
    )
