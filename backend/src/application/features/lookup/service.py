from collections.abc import Collection

from sqlmodel import Session, col, select, tuple_

from application.features.lookup.models import LookupCategory, LookupValue


def get_lookup_values(db: Session, category: str) -> list[LookupValue]:
    stmt = (
        select(LookupValue)
        .where(LookupValue.category == category)
        .order_by(col(LookupValue.sort_order))
    )
    return list(db.exec(stmt).all())


def are_active_codes(
    db: Session, codes: Collection[tuple[LookupCategory, str]]
) -> dict[tuple[LookupCategory, str], bool]:
    stmt = select(LookupValue.category, LookupValue.code).where(
        tuple_(col(LookupValue.category), col(LookupValue.code)).in_(codes),
        LookupValue.is_active == True,
    )
    active = set(db.exec(stmt).all())
    return {pair: pair in active for pair in codes}
