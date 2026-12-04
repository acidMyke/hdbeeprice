# If there is any changes that needed to be done here, please discuss with JJ
# Otherwise, the changes you made may be refactored/excluded

from collections.abc import AsyncGenerator, Sequence
from typing import Annotated, Any, Literal, cast

from fastapi import Depends
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import QueryableAttribute
from sqlalchemy.orm import selectinload as _sa_selectinload
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from application.core.settings.database import database_settings as settings

async_database_engine = create_async_engine(
    settings.async_connection_string,
    echo=settings.SQL_ECHO,
)

ml_async_session_factory = async_sessionmaker(
    async_database_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session() -> AsyncGenerator[AsyncSession]:
    async with ml_async_session_factory() as session:
        yield session


AsyncSessionDep = Annotated[AsyncSession, Depends(get_session)]

ml_async_database_engine = create_async_engine(
    settings.async_ml_connection_string,
    echo=settings.SQL_ECHO,
)


ml_async_session_factory = async_sessionmaker(
    ml_async_database_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_ml_session() -> AsyncGenerator[AsyncSession]:
    async with ml_async_session_factory() as session:
        yield session


AsyncMLSessionDep = Annotated[AsyncSession, Depends(get_ml_session)]


# Database helpers
type RelAttr = (
    SQLModel | Sequence[SQLModel] | QueryableAttribute[Any] | Literal["*"] | None
)


def selectinload(*keys: RelAttr):
    return _sa_selectinload(*cast(tuple[Any, ...], keys))
