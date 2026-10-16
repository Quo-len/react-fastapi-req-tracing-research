from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import update
from models.models import Experiment
from typing import List, Optional

async def get_experiments(db: AsyncSession, project_id: str) -> List[Experiment]:
    result = await db.execute(select(Experiment).where(Experiment.project_id == project_id))
    return list(result.scalars().all())

async def mark_experiments_outdated(db: AsyncSession, project_id: str) -> int:
    """Позначає всі попередні експерименти проєкту як застарілі при зміні набору вимог."""
    stmt = (
        update(Experiment)
        .where(Experiment.project_id == project_id)
        .values(is_outdated=True)
    )
    res = await db.execute(stmt)
    await db.commit()
    return res.rowcount or 0

async def create_experiment(
    db: AsyncSession, 
    project_id: str, 
    method: str, 
    threshold: float, 
    execution_time: float, 
    link_count: int = 0, 
    alpha: float = 0.60,
    precision: Optional[float] = 0.0, 
    recall: Optional[float] = 0.0, 
    f1: Optional[float] = 0.0, 
    fdr: Optional[float] = 0.0, 
    tp: Optional[int] = 0, 
    fp: Optional[int] = 0, 
    fn: Optional[int] = 0, 
    tn: Optional[int] = 0
) -> Experiment:
    exp = Experiment(
        project_id=project_id, 
        method=method, 
        threshold=threshold, 
        alpha=alpha,
        is_outdated=False,
        execution_time=execution_time, 
        link_count=link_count,
        precision=precision,
        recall=recall,
        f1=f1,
        fdr=fdr,
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn
    )
    db.add(exp)
    await db.commit()
    await db.refresh(exp)
    return exp
