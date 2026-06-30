"""Alembic environment configuration.

This module configures Alembic for database migrations, including
target metadata setup and online/offline migration execution.
"""
import asyncio
import os
import sys
from logging.config import fileConfig

from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.core.config import settings
from app.db.base import Base

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
fileConfig(config.config_file_name)

# set sqlalchemy.url from settings
config.set_main_option('sqlalchemy.url', settings.DATABASE_URL)

target_metadata = Base.metadata


def run_migrations_offline():
    """Run migrations in 'offline' mode.

    Emits SQL to standard output without executing against database.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode.

    Connects to database and executes migrations in a real connection.
    """
    async def run_async_migrations():
        connectable = create_async_engine(
            config.get_main_option("sqlalchemy.url"), future=True
        )
        async with connectable.begin() as connection:
            await connection.run_sync(context.configure, connection=connection, target_metadata=target_metadata)
            await connection.run_sync(context.run_migrations)
        await connectable.dispose()

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
