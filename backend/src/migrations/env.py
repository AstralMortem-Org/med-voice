"""Runs only through shared.infrastructure.migrate.upgrade: every clinic is a schema with its own version."""

from alembic import context
from sqlalchemy import text

connection = context.config.attributes["connection"]
schema = context.config.attributes["schema"]

# Until the end of the transaction, so the migrations need no schema names.
connection.execute(text("SELECT set_config('search_path', :path, true)"), {"path": f'"{schema}"'})
context.configure(connection=connection)
with context.begin_transaction():
    context.run_migrations()
