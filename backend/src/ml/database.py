from __future__ import annotations

from typing import Any
from urllib.parse import quote_plus

from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.engine import Engine

from application.core.models import MLSQLModel
from application.core.settings.database import database_settings as settings


def get_ml_metadata() -> MetaData:
    return MLSQLModel.metadata


def _build_engine(database: str | None = None) -> Engine:
    if database is None:
        url = settings.sync_ml_connection_string
    else:
        username = quote_plus(settings.POSTGRES_USER)
        password = quote_plus(settings.POSTGRES_PASSWORD.get_secret_value())
        url = (
            f"postgresql+psycopg://{username}:{password}"
            f"@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{database}"
        )

    return create_engine(url, echo=settings.SQL_ECHO)


def _quote_identifier(name: str) -> str:
    return name.replace('"', '""')


def ensure_ml_database() -> None:
    engine = _build_engine("postgres")
    try:
        with engine.connect() as connection:
            connection = connection.execution_options(isolation_level="AUTOCOMMIT")
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": settings.POSTGRES_ML_DB},
            ).scalar()

            if exists:
                print(f"ML database {settings.POSTGRES_ML_DB} already exists.")
                return

            database_name = _quote_identifier(settings.POSTGRES_ML_DB)
            connection.execute(text(f'CREATE DATABASE "{database_name}"'))
            print(f"Created ML database {settings.POSTGRES_ML_DB}.")
    finally:
        engine.dispose()


def migrate_ml_database(*, dry_run: bool = False) -> None:
    try:
        from alembic.autogenerate import produce_migrations
        from alembic.migration import MigrationContext
        from alembic.operations.ops import (
            CreateTableOp,
            DropTableOp,
            ModifyTableOps,
        )
    except ImportError:
        print("Alembic is not installed; skipping ML schema migration.")
        return

    metadata = get_ml_metadata()

    def get_changed_tables(connection: Any) -> set[str]:
        context = MigrationContext.configure(
            connection,
            opts={
                "compare_type": True,
                "compare_server_default": True,
            },
        )
        migration_script = produce_migrations(context, metadata)
        changed_tables: set[str] = set()

        if migration_script.upgrade_ops:
            for op in migration_script.upgrade_ops.ops:
                if isinstance(op, (ModifyTableOps, DropTableOp, CreateTableOp)):
                    changed_tables.add(op.table_name)

        return changed_tables

    engine = _build_engine()
    try:
        with engine.begin() as connection:
            changed = get_changed_tables(connection)

            if not changed:
                print("All tables match. Nothing to do.")
                return

            print(f"Tables with schema differences: {changed}")

            if dry_run:
                print("Dry run: no changes applied.")
                return

            for table_name in changed:
                print(f"Dropping table: {table_name}")
                connection.execute(
                    text(
                        f'DROP TABLE IF EXISTS "{_quote_identifier(table_name)}" '
                        "CASCADE"
                    )
                )

            metadata.create_all(connection)
            print("Recreated missing tables.")
    finally:
        engine.dispose()


def prepare_ml_database(*, dry_run: bool = False) -> None:
    ensure_ml_database()
    migrate_ml_database(dry_run=dry_run)
