import pytest
from sqlalchemy import create_engine, inspect

from database import Base
from migrations import configure_sqlite_transactions, migrate_schema


@pytest.fixture
def legacy_engine(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    configure_sqlite_transactions(engine)
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE users (id TEXT PRIMARY KEY, username TEXT)")
        conn.exec_driver_sql(
            "INSERT INTO users VALUES ('u1', 'analyst'), ('u2', 'other')"
        )
        conn.exec_driver_sql(
            "CREATE TABLE projects (id TEXT PRIMARY KEY, name TEXT, owner_id TEXT NOT NULL)"
        )
        conn.exec_driver_sql(
            "INSERT INTO projects VALUES ('p1', 'First', 'u1'), ('p2', 'Second', 'u2')"
        )
        conn.exec_driver_sql(
            "CREATE TABLE requirements (id TEXT PRIMARY KEY, project_id TEXT, text TEXT)"
        )
        conn.exec_driver_sql(
            "INSERT INTO requirements VALUES ('r1', 'p1', 'Original requirement')"
        )
        conn.exec_driver_sql(
            "CREATE TABLE experiments (id TEXT PRIMARY KEY, project_id TEXT, alpha FLOAT, f1 FLOAT)"
        )
        conn.exec_driver_sql("CREATE INDEX ix_experiments_id ON experiments(id)")
        conn.exec_driver_sql("INSERT INTO experiments VALUES ('run1', 'p1', 0.6, 0.8)")
        conn.exec_driver_sql(
            "CREATE TABLE links (id TEXT PRIMARY KEY, project_id TEXT, experiment_id TEXT)"
        )
        conn.exec_driver_sql(
            "INSERT INTO links VALUES ('l1', 'p1', 'run1'), ('l2', 'p1', NULL)"
        )
    yield engine
    engine.dispose()


def test_migration_preserves_workspace_and_is_repeatable(legacy_engine):
    with legacy_engine.begin() as conn:
        migrate_schema(conn)
        migrate_schema(conn)
        assert set(inspect(conn).get_table_names()) == {
            "projects",
            "requirements",
            "links",
            "tracing_runs",
        }
        assert conn.exec_driver_sql("SELECT * FROM projects ORDER BY id").all() == [
            ("p1", "First"),
            ("p2", "Second"),
        ]
        assert conn.exec_driver_sql("SELECT * FROM tracing_runs").one() == (
            "run1",
            "p1",
            0.6,
            0.8,
        )
        assert conn.exec_driver_sql(
            "SELECT id, tracing_run_id FROM links ORDER BY id"
        ).all() == [("l1", "run1"), ("l2", None)]
        assert (
            conn.exec_driver_sql("SELECT text FROM requirements").scalar_one()
            == "Original requirement"
        )
        assert {i["name"] for i in inspect(conn).get_indexes("tracing_runs")} == {
            "ix_tracing_runs_id",
            "ix_tracing_runs_project_id",
        }


def test_migration_rollback_preserves_old_schema(legacy_engine):
    with pytest.raises(RuntimeError, match="abort"):
        with legacy_engine.begin() as conn:
            migrate_schema(conn)
            raise RuntimeError("abort")
    with legacy_engine.connect() as conn:
        assert "users" in inspect(conn).get_table_names()
        assert "experiments" in inspect(conn).get_table_names()
        assert (
            conn.exec_driver_sql(
                "SELECT owner_id FROM projects WHERE id='p1'"
            ).scalar_one()
            == "u1"
        )


def test_migration_refuses_ambiguous_tables_before_deleting_accounts(legacy_engine):
    with legacy_engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE tracing_runs (id TEXT PRIMARY KEY)")
    with pytest.raises(RuntimeError, match="Both experiments and tracing_runs"):
        with legacy_engine.begin() as conn:
            migrate_schema(conn)
    with legacy_engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM users").scalar_one() == 2


def test_migration_adds_batch_id_to_existing_runs(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'runs.db'}")
    configure_sqlite_transactions(engine)
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql(
                "CREATE TABLE runs (id TEXT PRIMARY KEY, dataset TEXT)"
            )
            conn.exec_driver_sql("INSERT INTO runs VALUES ('x1', 'S')")
            migrate_schema(conn)
            migrate_schema(conn)
            assert "batch_id" in {c["name"] for c in inspect(conn).get_columns("runs")}
            assert conn.exec_driver_sql(
                "SELECT id, dataset, batch_id FROM runs"
            ).one() == ("x1", "S", None)
    finally:
        engine.dispose()


def test_fresh_schema_has_no_accounts_or_legacy_names(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'fresh.db'}")
    configure_sqlite_transactions(engine)
    try:
        with engine.begin() as conn:
            migrate_schema(conn)
            Base.metadata.create_all(conn)
            migrate_schema(conn)
            assert set(inspect(conn).get_table_names()) == {
                "projects",
                "requirements",
                "links",
                "tracing_runs",
                "runs",
            }
            assert "owner_id" not in {
                c["name"] for c in inspect(conn).get_columns("projects")
            }
            assert "tracing_run_id" in {
                c["name"] for c in inspect(conn).get_columns("links")
            }
    finally:
        engine.dispose()
