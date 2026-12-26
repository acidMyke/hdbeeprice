from logging.config import fileConfig

from alembic import command, context
from alembic.script import ScriptDirectory
from sqlmodel import Session

from application.core.database import database_engine
from application.core.settings.database import database_settings as settings
from application.model_metadata import app_metadata
from application.seeds import sync_all_seeds

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    context.configure(
        url=settings.sync_connection_string,
        target_metadata=app_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def is_upgrade_to_head() -> bool:
    """Seeds use the current models, so the schema has to be at the latest revision."""
    invoked_command = getattr(config.cmd_opts, "cmd", (None,))[0]
    current_heads = set(context.get_context().get_current_heads())
    latest_heads = set(ScriptDirectory.from_config(config).get_heads())
    return invoked_command is command.upgrade and current_heads == latest_heads


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """

    with database_engine.connect() as connection:
        context.configure(connection=connection, target_metadata=app_metadata)

        with context.begin_transaction():
            context.run_migrations()

            if is_upgrade_to_head():
                x_arguments = context.get_x_argument(as_dictionary=True)
                prune = x_arguments.get("prune") == "true"

                with Session(connection) as session:
                    sync_all_seeds(session, prune=prune)
                    session.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
