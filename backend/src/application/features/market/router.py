from fastapi import APIRouter, status

from application.core.api_error import api_error_responses
from application.features.auth.deps import CurrentUser
from application.features.market.models import BlockLookup, PostalCode

router = APIRouter()


@router.get(
    "/blocks/lookup",
    response_model=BlockLookup,
    responses=api_error_responses(status.HTTP_404_NOT_FOUND),
)
def lookup_block_by_postal_code(
    _user: CurrentUser, postal_code: PostalCode
) -> BlockLookup:
    raise NotImplementedError()
