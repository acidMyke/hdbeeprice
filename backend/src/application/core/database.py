# If there is any changes that needed to be done here, please discuss with JJ
# Otherwise, the changes you made may be refactored/excluded

from typing import Annotated

from adbc_driver_postgresql.dbapi import Connection, connect
from fastapi import Depends
from sqlalchemy import create_engine
from sqlmodel import Session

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
