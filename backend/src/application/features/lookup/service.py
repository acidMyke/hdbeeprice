from sqlmodel import Session, col, select

from application.features.lookup.models import LookupValue


def get_lookup_values(db: Session, category: str) -> list[LookupValue]:
    stmt = (
        select(LookupValue)
        .where(LookupValue.category == category)
        .order_by(col(LookupValue.sort_order))
    )
    return list(db.exec(stmt).all())
