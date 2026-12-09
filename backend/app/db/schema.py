"""Lightweight, idempotent runtime schema migration.

The project creates tables via ``Base.metadata.create_all`` on startup, which
does **not** add columns to tables that already exist.  This module fills that
gap for evolutionary columns added after the initial schema, in a way that
works for both SQLite and MySQL.
"""

import logging
from sqlalchemy import Engine, inspect, text

logger = logging.getLogger(__name__)

# (table_name, column_name, DDL fragment after "ADD COLUMN")
EVOLUTIONARY_COLUMNS = (
    ("documents", "current_version_id", "INTEGER"),
    ("documents", "change_reason", "VARCHAR(1000)"),
    ("device_status_requests", "current_status", "VARCHAR(32)"),
)


def ensure_evolutionary_columns(engine: Engine) -> None:
    """Add any missing evolutionary columns.  Safe to call on every startup."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    with engine.begin() as conn:
        for table, column, ddl in EVOLUTIONARY_COLUMNS:
            if table not in existing_tables:
                continue
            columns = {c["name"] for c in inspector.get_columns(table)}
            if column in columns:
                continue
            logger.info("Adding evolutionary column %s.%s", table, column)
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
