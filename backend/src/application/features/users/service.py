from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import status
from sqlalchemy import func
from sqlmodel import Session, desc, select

from application.core.api_error import ApiError, ApiErrorCode
from application.features.lookup.models import LookupCategory
from application.features.lookup.seed import (
    MAX_BUDGET,
    MAX_PREFERRED_TOWNS,
    MIN_BUDGET,
)
from application.features.lookup.service import are_active_codes, get_lookup_values
from application.features.users.models import (
    CreateUser,
    User,
    UserEmail,
    UserName,
    UserProfile,
    UserProfilePayload,
)


def create_user(db: Session, payload: CreateUser):
    user = User(is_verified=False)
    db.add(user)
    user_email = UserEmail(user_id=user.id, email=payload.email.strip().lower())
    user_name = UserName(user_id=user.id, name=payload.name.strip(), is_active=True)
    db.add(user_email)
    db.add(user_name)
    return user


def get_user_emails_by_address(db: Session, email: str) -> list[UserEmail]:
    stmt = (
        select(UserEmail)
        .where(
            func.lower(UserEmail.email) == email.strip().lower(),
            UserEmail.deleted_at == None,
        )
        .order_by(desc(UserEmail.created_at))
    )
    return list(db.exec(stmt).all())


def get_user_primary_email(db: Session, user_id: UUID) -> str | None:
    stmt = (
        select(UserEmail)
        .where(
            UserEmail.user_id == user_id,
            UserEmail.deleted_at == None,
        )
        .order_by(desc(UserEmail.created_at))
    )
    user_email = db.exec(stmt).first()

    return user_email.email if user_email else None


def get_user_active_name(db: Session, user_id: UUID) -> str | None:
    stmt = (
        select(UserName)
        .where(UserName.user_id == user_id, UserName.is_active == True)
        .order_by(desc(UserName.created_at))
    )
    user_name = db.exec(stmt).first()

    return user_name.name if user_name else None


def get_user_profile(db: Session, user_id: UUID) -> UserProfile | None:
    return db.exec(select(UserProfile).where(UserProfile.user_id == user_id)).first()


def is_profile_complete(profile: UserProfile | None) -> bool:
    return profile is not None and (
        len(profile.preferred_towns) > 0
        and profile.near_school is not None
        and profile.household_type is not None
        and profile.goal is not None
    )


PROFILE_SKIP_DURATION = timedelta(days=1)


def skip_user_profile(db: Session, user: User) -> None:
    user.profile_skipped_at = datetime.now(UTC)
    db.add(user)
    db.commit()


def is_profile_skipped(user: User) -> bool:
    skipped_at = user.profile_skipped_at
    return (
        skipped_at is not None
        and datetime.now(UTC) - skipped_at < PROFILE_SKIP_DURATION
    )


def check_profile_limits(db: Session, payload: UserProfilePayload) -> None:
    limits = {
        setting.code: int(setting.label)
        for setting in get_lookup_values(db, LookupCategory.PROFILE_LIMIT)
    }

    max_towns = limits[MAX_PREFERRED_TOWNS]
    if len(payload.preferred_towns) > max_towns:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.TOO_MANY_TOWNS,
            f"Pick at most {max_towns} preferred towns",
            "preferred_towns",
        )

    min_budget, max_budget = limits[MIN_BUDGET], limits[MAX_BUDGET]
    budgets = {"budget_min": payload.budget_min, "budget_max": payload.budget_max}
    for field, budget in budgets.items():
        if budget is not None and not min_budget <= budget <= max_budget:
            raise ApiError(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                ApiErrorCode.BUDGET_OUT_OF_RANGE,
                f"Budget must be between ${min_budget:,} and ${max_budget:,}",
                field,
            )


def save_user_profile(
    db: Session, user_id: UUID, payload: UserProfilePayload
) -> UserProfile:
    check_profile_limits(db, payload)

    values = payload.model_dump()
    profile = get_user_profile(db, user_id)

    answers = {
        "household_type": (LookupCategory.HOUSEHOLD_TYPE, payload.household_type),
        "goal": (LookupCategory.USER_GOAL, payload.goal),
    }
    codes = {
        field: (category, code)
        for field, (category, code) in answers.items()
        if code is not None
    }
    is_active = are_active_codes(db, codes.values())
    for field, pair in codes.items():
        is_unchanged = profile and getattr(profile, field) == values[field]
        if not is_unchanged and not is_active[pair]:
            raise ApiError(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                ApiErrorCode.VALUE_NOT_SUPPORTED,
                "This option is not available, please pick another one",
                field,
            )

    if profile:
        profile.sqlmodel_update(values)
    else:
        profile = UserProfile(user_id=user_id, **values)

    db.add(profile)
    db.commit()
    db.refresh(profile)

    return profile
