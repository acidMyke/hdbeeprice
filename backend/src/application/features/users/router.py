from fastapi import APIRouter, status

from application.core.api_error import ApiError, ApiErrorCode, api_error_responses
from application.core.database import DatabaseSession
from application.features.auth.deps import CurrentUser
from application.features.users.models import (
    UserProfile,
    UserProfilePayload,
    UserProfileResponse,
)
from application.features.users.service import (
    get_user_profile,
    save_user_profile,
    skip_user_profile,
)

router = APIRouter()


@router.get(
    "/profile",
    response_model=UserProfileResponse,
    responses=api_error_responses(status.HTTP_404_NOT_FOUND),
)
def read_profile(db: DatabaseSession, user: CurrentUser) -> UserProfile:
    profile = get_user_profile(db, user.id)
    if not profile:
        raise ApiError(
            status.HTTP_404_NOT_FOUND,
            ApiErrorCode.PROFILE_NOT_COMPLETED,
            "Profile not completed",
        )

    return profile


@router.put(
    "/profile",
    response_model=UserProfileResponse,
    responses=api_error_responses(status.HTTP_422_UNPROCESSABLE_CONTENT),
)
def update_profile(
    db: DatabaseSession, user: CurrentUser, payload: UserProfilePayload
) -> UserProfile:
    return save_user_profile(db, user.id, payload)


@router.post("/profile/skip", status_code=status.HTTP_204_NO_CONTENT)
def skip_profile(db: DatabaseSession, user: CurrentUser) -> None:
    skip_user_profile(db, user)
