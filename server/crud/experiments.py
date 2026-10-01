from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.models import Experiment
from typing import List

async def get_experiments(db: AsyncSession, project_id: str) -> List[Experiment]:
    result = await db.execute(select(Experiment).where(Experiment.project_id == project_id))
    return list(result.scalars().all())

async def create_experiment(db: AsyncSession, project_id: str, method: str, threshold: float, execution_time: float, link_count: int = 0, precision: float = 0.0, recall: float = 0.0, f1: float = 0.0, fdr: float = 0.0, tp: int = 0, fp: int = 0, fn: int = 0, tn: int = 0) -> Experiment:
    exp = Experiment(
        project_id=project_id, 
        method=method, 
        threshold=threshold, 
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
