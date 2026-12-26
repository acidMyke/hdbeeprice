# If there is any changes that needed to be done here, please discuss with JJ
# Otherwise, the changes you made may be refactored/excluded

from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass
from typing import Annotated, Literal

from adbc_driver_postgresql.dbapi import Connection, connect
from fastapi import Depends
from sqlalchemy import create_engine
from sqlmodel import Session, SQLModel, select

from application.core.settings.base import common_settings
from application.core.settings.database import database_settings as settings

database_engine = create_engine(
    settings.sync_connection_string,
    echo=settings.SQL_ECHO,
)


def __get_session():
    with Session(database_engine) as session:
        yield session


DatabaseSession = Annotated[Session, Depends(__get_session)]

# ML Database
ml_database_engine = create_engine(
    settings.sync_ml_connection_string,
    echo=settings.SQL_ECHO,
)


def __get_ml_session():
    with Session(ml_database_engine) as ml_session:
        yield ml_session


MLDatabaseSession = Annotated[Session, Depends(__get_ml_session)]


def get_adbc_ml_connection():
    connection = connect(settings.adbc_ml_connection_string)
    try:
        yield connection
        connection.commit()
    except:
        connection.rollback()
        raise
    finally:
        connection.close()


MlAdbcConnectionDep = Annotated[Connection, Depends(get_adbc_ml_connection)]


@dataclass(frozen=True)
class Seed[ModelT: SQLModel]:
    model: type[ModelT]
    rows: Sequence[ModelT]
    key: Callable[[ModelT], Hashable]
    prunable: bool = False
    env: Literal["prd", "nprd", "both"] = "both"
    exclude_fields: frozenset[str] = frozenset({"id", "created_at", "updated_at"})


@dataclass
class SeedResult:
    inserted: int = 0
    updated: int = 0
    deleted: int = 0


def sync_seed[ModelT: SQLModel](
    db: Session,
    seed: Seed[ModelT],
    *,
    prune: bool = False,
) -> SeedResult:
    wanted = {seed.key(row): row for row in seed.rows}
    if len(wanted) != len(seed.rows):
        raise ValueError(f"{seed.model.__name__} seed has rows with the same key")

    result = SeedResult()
    seen: set[Hashable] = set()

    exclude = set(seed.exclude_fields)
    current_env = "prd" if common_settings.IS_PROD else "nprod"

    if seed.env not in ("both", current_env):
        return result

    for existing in db.exec(select(seed.model)).all():
        key = seed.key(existing)
        row = wanted.get(key)

        if row is None or key in seen:
            if prune and seed.prunable:
                db.delete(existing)
                result.deleted += 1
            continue

        seen.add(key)
        existing.sqlmodel_update(row.model_dump(exclude=exclude))
        if db.is_modified(existing):
            result.updated += 1

    for key, row in wanted.items():
        if key not in seen:
            db.add(seed.model(**row.model_dump(exclude=exclude)))
            result.inserted += 1

    db.flush()
    return result
