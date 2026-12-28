from fastapi import APIRouter, HTTPException, status

from application.core.database import DatabaseSession
from application.features.auth.deps import CurrentUser
from application.features.users.models import (
    UserProfile,
    UserProfilePayload,
    UserProfileResponse,
)
from application.features.users.service import (
    InvalidProfileError,
    get_user_profile,
    save_user_profile,
    skip_user_profile,
)

router = APIRouter()


@router.get("/profile", response_model=UserProfileResponse)
def read_profile(db: DatabaseSession, user: CurrentUser) -> UserProfile:
    profile = get_user_profile(db, user.id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not completed",
        )

    return profile


@router.put("/profile", response_model=UserProfileResponse)
def update_profile(
    db: DatabaseSession, user: CurrentUser, payload: UserProfilePayload
) -> UserProfile:
    try:
        return save_user_profile(db, user.id, payload)
    except InvalidProfileError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.post("/profile/skip", status_code=status.HTTP_204_NO_CONTENT)
def skip_profile(db: DatabaseSession, user: CurrentUser) -> None:
    skip_user_profile(db, user)
