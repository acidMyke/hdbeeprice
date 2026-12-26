from fastapi import APIRouter, HTTPException, status

from application.core.database import DatabaseSession
from application.features.lookup.models import (
    LookupCategory,
    LookupValue,
    LookupValueResponse,
)
from application.features.lookup.service import get_lookup_values

router = APIRouter()


@router.get("/{category}", response_model=list[LookupValueResponse])
def list_lookup_values(
    db: DatabaseSession, category: LookupCategory
) -> list[LookupValue]:
    values = get_lookup_values(db, category)
    if not values:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unknown lookup category",
        )

    return values
