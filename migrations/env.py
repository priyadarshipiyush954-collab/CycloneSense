import os

from alembic import context
from sqlalchemy import create_engine, text

with create_engine(os.environ["MIGRATION_URL"]).connect() as connection:
    context.configure(connection=connection, transactional_ddl=True)
    with context.begin_transaction():
        connection.execute(text("SELECT pg_advisory_xact_lock(74532789)"))
        context.run_migrations()
