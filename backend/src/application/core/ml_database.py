import logging

from alembic.autogenerate import produce_migrations
from alembic.migration import MigrationContext
from alembic.operations.ops import CreateTableOp, ModifyTableOps
from sqlalchemy import Connection, MetaData, Table, text

from application.core.database import database_engine, ml_database_engine
from application.core.settings.database import database_settings as settings

logger = logging.getLogger(__name__)


def ensure_ml_database() -> None:
    database_name = settings.POSTGRES_ML_DB

    with database_engine.connect() as connection:
        connection_without_transaction = connection.execution_options(
            isolation_level="AUTOCOMMIT"
        )
        database_exists = connection_without_transaction.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :database_name"),
            {"database_name": database_name},
        )
        if not database_exists:
            quoted_name = connection.dialect.identifier_preparer.quote(database_name)
            connection_without_transaction.execute(
                text(f"CREATE DATABASE {quoted_name}")
            )
            logger.info("Created ML database: %s", database_name)

    with ml_database_engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))


def sync_ml_tables(metadata: MetaData) -> None:
    with ml_database_engine.begin() as connection:
        outdated_tables = _find_outdated_tables(connection, metadata)
        if not outdated_tables:
            logger.info("ML tables are up to date.")
            return

        logger.info("Recreating ML tables: %s", _join_table_names(outdated_tables))
        _drop_tables(connection, outdated_tables)
        metadata.create_all(connection, tables=outdated_tables)
        _roll_back_if_still_outdated(connection, metadata)


def _find_outdated_tables(connection: Connection, metadata: MetaData) -> list[Table]:
    outdated_names = _find_names_of_changed_tables(connection, metadata)
    parents_before_children = metadata.sorted_tables

    for table in parents_before_children:
        if _references_any_table(table, outdated_names):
            outdated_names.add(table.name)

    return [table for table in parents_before_children if table.name in outdated_names]


def _find_names_of_changed_tables(
    connection: Connection, metadata: MetaData
) -> set[str]:
    def is_defined_in_our_models(
        object_name: str | None, object_type: str, _parent_names: object
    ) -> bool:
        return object_type != "table" or object_name in metadata.tables

    migration_context = MigrationContext.configure(
        connection,
        opts={
            "include_name": is_defined_in_our_models,
            "compare_type": True,
            "compare_server_default": True,
        },
    )
    required_changes = produce_migrations(migration_context, metadata).upgrade_ops
    if required_changes is None:
        return set()

    return {
        change.table_name
        for change in required_changes.ops
        if isinstance(change, (CreateTableOp, ModifyTableOps))
    }


def _references_any_table(table: Table, table_names: set[str]) -> bool:
    return any(
        foreign_key.column.table.name in table_names
        for foreign_key in table.foreign_keys
    )


def _drop_tables(connection: Connection, tables: list[Table]) -> None:
    for table in tables:
        quoted_name = connection.dialect.identifier_preparer.format_table(table)
        connection.execute(text(f"DROP TABLE IF EXISTS {quoted_name} CASCADE"))


def _roll_back_if_still_outdated(connection: Connection, metadata: MetaData) -> None:
    still_outdated_tables = _find_outdated_tables(connection, metadata)
    if still_outdated_tables:
        raise RuntimeError(
            "Rolled back, these ML tables would be recreated on every run: "
            f"{_join_table_names(still_outdated_tables)}"
        )


def _join_table_names(tables: list[Table]) -> str:
    return ", ".join(table.name for table in tables)
