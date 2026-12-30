from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection

MIGRATIONS = Path(__file__).parents[2] / "migrations"


def upgrade(connection: Connection, history: str, schema: str, revision: str = "head") -> None:
    """Brings one schema to the newest version (or `revision`), inside the caller's transaction."""
    cfg = Config()
    cfg.set_main_option("script_location", str(MIGRATIONS))
    cfg.set_main_option("version_locations", str(MIGRATIONS / history))
    cfg.set_main_option("path_separator", "os")
    cfg.attributes.update(connection=connection, schema=schema)
    command.upgrade(cfg, revision)
