from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete, or_, and_
from models.models import Requirement, Link
from crud.tracing_runs import mark_tracing_runs_outdated
from typing import List, Optional
from datetime import datetime
from logic.structuring import extract_all_variants
import json

async def get_requirements(db: AsyncSession, project_id: str) -> List[Requirement]:
    result = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
    return list(result.scalars().all())

async def create_requirement(
    db: AsyncSession, 
    project_id: str, 
    custom_id: str, 
    text: str, 
    file_name: str = "manual", 
    component: str = "Загальні",
    category: str = "Functional", 
    priority: str = "Medium",
    structured_data: Optional[str] = None
) -> Requirement:
    if not structured_data:
        variants = extract_all_variants(text)
        structured_data = json.dumps(variants, ensure_ascii=False)
    
    req = Requirement(
        project_id=project_id, 
        custom_id=custom_id, 
        text=text, 
        file_name=file_name,
        component=component,
        category=category,
        priority=priority,
        structured_data=structured_data,
        version="1.0.0"
    )
    db.add(req)
    await mark_tracing_runs_outdated(db, project_id)
    await db.commit()
    await db.refresh(req)
    return req

async def update_requirement(
    db: AsyncSession,
    project_id: str,
    req_id: str,
    text: Optional[str] = None,
    custom_id: Optional[str] = None,
    component: Optional[str] = None,
    structured_data: Optional[str] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None
) -> Optional[Requirement]:
    res = await db.execute(
        select(Requirement).where(and_(Requirement.id == req_id, Requirement.project_id == project_id))
    )
    req = res.scalars().first()
    if not req:
        return None

    # Знімок попереднього стану перед оновленням
    snapshot_data = {
        "version": req.version,
        "text": req.text,
        "custom_id": req.custom_id,
        "component": req.component,
        "structured_data": req.structured_data,
        "updated_at": req.updated_at.isoformat() if req.updated_at else None
    }
    req.previous_snapshot = json.dumps(snapshot_data, ensure_ascii=False)

    text_changed = (text is not None and text.strip() != req.text.strip())
    comp_changed = (component is not None and component.strip() != (req.component or "").strip())
    # Edited AOC/RAE fields feed the structural score, so they also invalidate earlier runs.
    structure_changed = (structured_data is not None and structured_data != req.structured_data)
    
    if text is not None:
        req.text = text.strip()
    if custom_id is not None:
        req.custom_id = custom_id.strip()
    if component is not None:
        req.component = component.strip()
    if category is not None:
        req.category = category.strip()
    if priority is not None:
        req.priority = priority.strip()

    # Якщо текст змінився, а нові структурні дані не передані явно:
    # автоматично оновлюємо структуру під новий текст (запобігаємо використанню старої структури)
    if structured_data is not None:
        req.structured_data = structured_data
    elif text_changed:
        variants = extract_all_variants(req.text)
        req.structured_data = json.dumps(variants, ensure_ascii=False)

    # Оновлення версії вимоги
    parts = (req.version or "1.0.0").split(".")
    if len(parts) == 3 and parts[2].isdigit():
        req.version = f"{parts[0]}.{parts[1]}.{int(parts[2]) + 1}"
    else:
        req.version = "1.0.1"

    req.updated_at = datetime.utcnow()
    
    if text_changed or comp_changed or structure_changed:
        await mark_tracing_runs_outdated(db, project_id)

    await db.commit()
    await db.refresh(req)
    return req

async def delete_all_requirements(db: AsyncSession, project_id: str):
    reqs = await get_requirements(db, project_id)
    req_ids = [r.id for r in reqs]
    
    await db.execute(delete(Requirement).where(Requirement.project_id == project_id))
    if req_ids:
        await db.execute(delete(Link).where(and_(
            Link.project_id == project_id,
            or_(Link.source_id.in_(req_ids), Link.target_id.in_(req_ids))
        )))
    await mark_tracing_runs_outdated(db, project_id)
    await db.commit()
