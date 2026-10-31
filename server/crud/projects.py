from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete, and_
from models.models import Project, Requirement, Link, TracingRun
from typing import List, Optional


async def get_projects(db: AsyncSession) -> List[Project]:
    result = await db.execute(select(Project))
    return list(result.scalars().all())


async def get_project(db: AsyncSession, project_id: str) -> Optional[Project]:
    result = await db.execute(select(Project).where(Project.id == project_id))
    return result.scalars().first()


async def create_project(
    db: AsyncSession, name: str, description: Optional[str]
) -> Project:
    project = Project(name=name, description=description)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def delete_project(db: AsyncSession, project_id: str):
    await db.execute(delete(Project).where(Project.id == project_id))
    await db.execute(delete(Requirement).where(Requirement.project_id == project_id))
    await db.execute(delete(TracingRun).where(TracingRun.project_id == project_id))
    await db.execute(delete(Link).where(Link.project_id == project_id))
    await db.commit()
