from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
from models.models import Link
from typing import List, Optional

async def get_links(db: AsyncSession, project_id: str, tracing_run_id: Optional[str] = None) -> List[Link]:
    conditions = [Link.project_id == project_id]
    if tracing_run_id:
        conditions.append(Link.tracing_run_id == tracing_run_id)
    else:
        conditions.append(Link.tracing_run_id == None)
        
    result = await db.execute(select(Link).where(and_(*conditions)))
    return list(result.scalars().all())
