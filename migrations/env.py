import os

from alembic import context
from sqlalchemy import create_engine

with create_engine(os.environ["MIGRATION_URL"]).connect() as connection:
    context.configure(connection=connection, transactional_ddl=True)
    with context.begin_transaction():
        context.run_migrations()
