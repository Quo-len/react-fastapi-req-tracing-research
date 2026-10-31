"""Посилальна цілісність на рівні СКБД: обмеження FOREIGN KEY з ON DELETE CASCADE."""

import pytest
from sqlalchemy import create_engine, delete, func, inspect, select
from sqlalchemy.exc import IntegrityError

from database import Base
from migrations import configure_sqlite_transactions, migrate_schema
from models.models import Link, Project, Requirement, TracingRun


async def _seed(db):
    project = Project(name="P")
    db.add(project)
    await db.flush()
    r1 = Requirement(custom_id="R1", text="a", project_id=project.id, file_name="f")
    r2 = Requirement(custom_id="R2", text="b", project_id=project.id, file_name="f")
    run = TracingRun(
        project_id=project.id, method="TF-IDF", threshold=0.4, execution_time=1.0
    )
    db.add_all([r1, r2, run])
    await db.flush()
    db.add_all(
        [
            Link(
                source_id=r1.id,
                target_id=r2.id,
                similarity_score=0.9,
                method="TF-IDF",
                tracing_run_id=run.id,
                project_id=project.id,
            ),
            Link(
                source_id=r1.id,
                target_id=r2.id,
                similarity_score=1.0,
                method="Manual",
                is_manual=True,
                project_id=project.id,
            ),
        ]
    )
    await db.commit()
    return project, r1, run


async def _count(db, model):
    return (await db.execute(select(func.count()).select_from(model))).scalar_one()


async def test_link_to_missing_requirement_is_rejected(test_db):
    project, r1, _ = await _seed(test_db)
    test_db.add(
        Link(
            source_id=r1.id,
            target_id="missing",
            similarity_score=0.5,
            method="Manual",
            project_id=project.id,
        )
    )
    with pytest.raises(IntegrityError):
        await test_db.commit()
    await test_db.rollback()


async def test_deleting_requirement_cascades_to_links(test_db):
    _, r1, _ = await _seed(test_db)
    await test_db.execute(delete(Requirement).where(Requirement.id == r1.id))
    await test_db.commit()
    assert await _count(test_db, Link) == 0


async def test_deleting_run_keeps_manual_links(test_db):
    _, _, run = await _seed(test_db)
    await test_db.execute(delete(TracingRun).where(TracingRun.id == run.id))
    await test_db.commit()
    links = (await test_db.execute(select(Link))).scalars().all()
    assert [l.is_manual for l in links] == [True]


async def test_deleting_project_cascades_to_all_dependents(test_db):
    project, _, _ = await _seed(test_db)
    await test_db.execute(delete(Project).where(Project.id == project.id))
    await test_db.commit()
    for model in (Requirement, TracingRun, Link):
        assert await _count(test_db, model) == 0


def test_new_schema_declares_foreign_keys(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'fk.db'}")
    configure_sqlite_transactions(engine)
    with engine.begin() as conn:
        migrate_schema(conn)
        Base.metadata.create_all(conn)
        migrate_schema(conn)
        fks = {
            (
                fk["constrained_columns"][0],
                fk["referred_table"],
                fk["options"].get("ondelete"),
            )
            for fk in inspect(conn).get_foreign_keys("links")
        }
    engine.dispose()
    assert fks == {
        ("project_id", "projects", "CASCADE"),
        ("source_id", "requirements", "CASCADE"),
        ("target_id", "requirements", "CASCADE"),
        ("tracing_run_id", "tracing_runs", "CASCADE"),
    }
