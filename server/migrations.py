"""Idempotent migration to a single-user workspace and tracing run history.

Call migrate_schema inside engine.begin(), before metadata.create_all().
Project, requirement, link and run IDs/data are preserved. Account records and
project ownership are deliberately removed; keep a backup before upgrading.
On PostgreSQL the migration also adds FOREIGN KEY ... ON DELETE CASCADE constraints
to existing tables; orphaned rows that would violate them are deleted first.
SQLite cannot add constraints to existing tables, so only new SQLite databases get them.
"""

from sqlalchemy import event, inspect


def configure_sqlite_transactions(engine):
    """Make SQLite DDL participate in rollback, including on Python < 3.12."""
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def disable_legacy_transactions(dbapi_connection, _):
        dbapi_connection.isolation_level = None
        # SQLite перевіряє зовнішні ключі лише за ввімкненого параметра з'єднання.
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    @event.listens_for(engine, "begin")
    def begin_transaction(connection):
        connection.exec_driver_sql("BEGIN")


def migrate_schema(connection):
    dialect = connection.dialect.name
    if dialect not in {"postgresql", "sqlite"}:
        raise RuntimeError("Schema migration supports PostgreSQL and SQLite only")
    if dialect == "postgresql":
        # Serialize schema changes when more than one API worker starts.
        connection.exec_driver_sql("SELECT pg_advisory_xact_lock(2026111801)")

    inspector = inspect(connection)
    tables = set(inspector.get_table_names())
    if {"experiments", "tracing_runs"} <= tables:
        raise RuntimeError("Both experiments and tracing_runs exist; reconcile them before migration")
    link_columns = {c["name"] for c in inspector.get_columns("links")} if "links" in tables else set()
    if {"experiment_id", "tracing_run_id"} <= link_columns:
        raise RuntimeError("Both link run columns exist; reconcile them before migration")

    if "experiments" in tables:
        connection.exec_driver_sql("ALTER TABLE experiments RENAME TO tracing_runs")
        if dialect == "postgresql":
            pk = inspect(connection).get_pk_constraint("tracing_runs")
            if pk.get("name") == "experiments_pkey":
                connection.exec_driver_sql(
                    "ALTER TABLE tracing_runs RENAME CONSTRAINT experiments_pkey TO tracing_runs_pkey"
                )

    if "experiments" in tables or "tracing_runs" in tables:
        indexes = {i["name"] for i in inspect(connection).get_indexes("tracing_runs")}
        if "ix_experiments_id" in indexes:
            connection.exec_driver_sql("DROP INDEX ix_experiments_id")
            if "ix_tracing_runs_id" not in indexes:
                connection.exec_driver_sql("CREATE INDEX ix_tracing_runs_id ON tracing_runs (id)")

    if "experiment_id" in link_columns:
        connection.exec_driver_sql("ALTER TABLE links RENAME COLUMN experiment_id TO tracing_run_id")
    if "projects" in tables:
        columns = {c["name"] for c in inspector.get_columns("projects")}
        if "owner_id" in columns:
            connection.exec_driver_sql("ALTER TABLE projects DROP COLUMN owner_id")
    if "users" in tables:
        connection.exec_driver_sql("DROP TABLE users")
    if "runs" in tables:
        run_columns = {c["name"] for c in inspector.get_columns("runs")}
        if "batch_id" not in run_columns:
            # Групує записи різних методів, отримані одним запуском стенда.
            connection.exec_driver_sql("ALTER TABLE runs ADD COLUMN batch_id VARCHAR")
            connection.exec_driver_sql("CREATE INDEX ix_runs_batch_id ON runs (batch_id)")

    add_foreign_keys(connection)


# (таблиця, стовпець, батьківська таблиця); усі обмеження мають ON DELETE CASCADE.
FOREIGN_KEYS = [
    ("requirements", "project_id", "projects"),
    ("tracing_runs", "project_id", "projects"),
    ("links", "project_id", "projects"),
    ("links", "source_id", "requirements"),
    ("links", "target_id", "requirements"),
    ("links", "tracing_run_id", "tracing_runs"),
]


def add_foreign_keys(connection):
    """Додає індекси та обмеження зовнішніх ключів до таблиць, створених без них."""
    inspector = inspect(connection)
    tables = set(inspector.get_table_names())
    columns = {t: {c["name"] for c in inspector.get_columns(t)} for t in tables}
    present = [fk for fk in FOREIGN_KEYS if fk[0] in tables and fk[2] in tables and fk[1] in columns[fk[0]]]
    for table, column, _ in present:
        connection.exec_driver_sql(f"CREATE INDEX IF NOT EXISTS ix_{table}_{column} ON {table} ({column})")
    if connection.dialect.name != "postgresql":
        return
    for table, column, parent in present:
        existing = {
            tuple(fk["constrained_columns"]) for fk in inspect(connection).get_foreign_keys(table)
            if fk["referred_table"] == parent
        }
        if (column,) in existing:
            continue
        # Осиротілі рядки (посилання на неіснуючий запис) порушили б нове обмеження.
        connection.exec_driver_sql(
            f"DELETE FROM {table} WHERE {column} IS NOT NULL "
            f"AND NOT EXISTS (SELECT 1 FROM {parent} WHERE {parent}.id = {table}.{column})"
        )
        connection.exec_driver_sql(
            f"ALTER TABLE {table} ADD CONSTRAINT {table}_{column}_fkey FOREIGN KEY ({column}) "
            f"REFERENCES {parent} (id) ON DELETE CASCADE"
        )


async def main():
    from database import engine, Base
    from models import models  # Register all ORM tables before create_all.

    try:
        async with engine.begin() as connection:
            await connection.run_sync(migrate_schema)
            await connection.run_sync(Base.metadata.create_all)
        print("Schema ready: single-user workspace, tracing_runs history.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
