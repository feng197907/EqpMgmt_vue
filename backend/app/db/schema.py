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
    # ── P1-1 设备档案字段 ────────────────────────────────────────
    ("devices", "serial_no", "VARCHAR(128)"),
    ("devices", "manufacturer", "VARCHAR(128)"),
    ("devices", "supplier", "VARCHAR(128)"),
    ("devices", "asset_no", "VARCHAR(128)"),
    ("devices", "department", "VARCHAR(100)"),
    ("devices", "production_line", "VARCHAR(100)"),
    ("devices", "criticality", "VARCHAR(20)"),
    ("devices", "commission_date", "VARCHAR(20)"),
    ("devices", "warranty_until", "VARCHAR(20)"),
    ("devices", "owner", "VARCHAR(100)"),
    ("devices", "validation_status", "VARCHAR(30)"),
    # ── P1-8 文档定期复审 ────────────────────────────────────────
    ("documents", "review_cycle_days", "INTEGER"),
    ("documents", "next_review_date", "DATE"),
    ("documents", "last_review_at", "DATETIME"),
    ("documents", "last_review_by", "VARCHAR(128)"),
    # ── P1-4 停机与可靠性 ────────────────────────────────────────
    ("repair_record", "downtime_start", "DATETIME"),
    ("repair_record", "downtime_end", "DATETIME"),
    ("repair_record", "fault_category", "VARCHAR(50)"),
    ("repair_record", "production_line", "VARCHAR(100)"),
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
