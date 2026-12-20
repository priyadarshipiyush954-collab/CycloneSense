"""Explicit local bootstrap for a dedicated Compose database only."""
import os
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import create_engine

if __name__ == "__main__":
    command.upgrade(Config("alembic.ini"), "head")
    with create_engine(os.environ["MIGRATION_URL"],hide_parameters=True).begin() as conn:
        for role, name in [("cyclone_api","API_PASSWORD"),("cyclone_import","IMPORT_PASSWORD"),("cyclone_worker","WORKER_PASSWORD")]:
            if role=="cyclone_worker" and not os.getenv(name):
                continue
            password = os.environ[name]
            if len(password)<24 or not password.isalnum():
                raise ValueError("Use independent random hexadecimal passwords")
            conn.connection.driver_connection.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(role),sql.Literal(password)))
