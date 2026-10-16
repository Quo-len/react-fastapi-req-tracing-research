from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List
from database import get_db
from schemas import schemas
from models.models import Project, Requirement, Link, Experiment, User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_, delete
from auth import get_current_user
from crud import projects as projects_crud
from crud import requirements as requirements_crud
from crud import experiments as experiments_crud
from datetime import datetime
import re

router = APIRouter(prefix="/projects", tags=["projects"])

@router.post("/", response_model=schemas.ProjectOut)
async def create_project(project: schemas.ProjectCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    return await projects_crud.create_project(db, project.name, project.description, current_user.id)

@router.get("/", response_model=List[schemas.ProjectOut])
async def get_projects(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    return await projects_crud.get_projects(db, current_user.id)

@router.get("/{project_id}", response_model=schemas.ProjectOut)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.put("/{project_id}", response_model=schemas.ProjectOut)
async def update_project(project_id: str, project_update: schemas.ProjectCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project.name = project_update.name
    project.description = project_update.description
    await db.commit()
    await db.refresh(project)
    return project

@router.delete("/{project_id}")
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    await projects_crud.delete_project(db, project_id)
    return {"message": "Project and all associated data deleted"}

@router.post("/{project_id}/requirements", response_model=schemas.RequirementOut)
async def add_requirement_manual(project_id: str, requirement: schemas.RequirementBase, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return await requirements_crud.create_requirement(
        db, 
        project_id, 
        requirement.custom_id, 
        requirement.text, 
        requirement.file_name or "manual",
        component=requirement.component or "Загальні",
        category=requirement.category or "Functional",
        priority=requirement.priority or "Medium",
        structured_data=requirement.structured_data
    )

@router.post("/{project_id}/upload")
async def upload_artifacts(project_id: str, file: UploadFile = File(...), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    content = await file.read()
    from logic.importer import parse_requirements_file_content
    try:
        parsed_items = parse_requirements_file_content(content, file.filename or "uploaded.txt")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse requirements file: {str(e)}")

    if not parsed_items:
        raise HTTPException(status_code=400, detail="No requirements found in uploaded file")

    # Перевірка на дублікати custom_id відносно наявних у проєкті
    existing_reqs = await requirements_crud.get_requirements(db, project_id)
    existing_cids = {r.custom_id for r in existing_reqs}
    
    req_models = []
    seen_in_batch = set()
    components_found = set()

    for item in parsed_items:
        cid = item["custom_id"]
        # Якщо custom_id вже існує в поточному проєкті або батчі, робимо детерміноване розрізнення
        if cid in existing_cids or cid in seen_in_batch:
            idx = 2
            cand = f"{cid}_{idx}"
            while cand in existing_cids or cand in seen_in_batch:
                idx += 1
                cand = f"{cid}_{idx}"
            cid = cand

        seen_in_batch.add(cid)
        comp = item["component"] or "Загальні"
        components_found.add(comp)

        req_models.append(Requirement(
            custom_id=cid,
            text=item["text"],
            project_id=project_id,
            file_name=file.filename or "uploaded.txt",
            component=comp,
            structured_data=item["structured_data"],
            category=item.get("category", "Functional"),
            priority=item.get("priority", "Medium"),
            version="1.0.0"
        ))

    db.add_all(req_models)
    await db.commit()
    
    return {
        "message": f"Successfully uploaded {len(req_models)} requirements across {len(components_found)} components",
        "count": len(req_models),
        "components": list(components_found)
    }

@router.get("/{project_id}/requirements", response_model=List[schemas.RequirementOut])
async def get_requirements(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return await requirements_crud.get_requirements(db, project_id)

@router.put("/{project_id}/requirements/{req_id}", response_model=schemas.RequirementOut)
async def update_requirement(project_id: str, req_id: str, req_update: schemas.RequirementUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    updated = await requirements_crud.update_requirement(
        db,
        project_id=project_id,
        req_id=req_id,
        text=req_update.text,
        custom_id=req_update.custom_id,
        component=req_update.component,
        structured_data=req_update.structured_data,
        category=req_update.category,
        priority=req_update.priority
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Requirement not found")
    return updated

@router.delete("/{project_id}/requirements")
async def delete_all_requirements(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    await requirements_crud.delete_all_requirements(db, project_id)
    return {"message": "All requirements and their links deleted"}

@router.delete("/{project_id}/requirements/batch")
async def delete_requirements_batch(project_id: str, req_ids: List[str], db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Видаляємо лише вимоги, що належать саме цьому проєкту
    await db.execute(delete(Requirement).where(and_(Requirement.id.in_(req_ids), Requirement.project_id == project_id)))
    # Видаляємо зв'язки лише в межах цього проєкту
    await db.execute(delete(Link).where(and_(
        Link.project_id == project_id,
        or_(Link.source_id.in_(req_ids), Link.target_id.in_(req_ids))
    )))
    await experiments_crud.mark_experiments_outdated(db, project_id)
    await db.commit()
    return {"message": f"Deleted {len(req_ids)} requirements and their links"}

@router.delete("/{project_id}/requirements/{req_id}")
async def delete_requirement(project_id: str, req_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    req_res = await db.execute(select(Requirement).where(and_(Requirement.id == req_id, Requirement.project_id == project_id)))
    req = req_res.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
        
    await db.execute(delete(Requirement).where(and_(Requirement.id == req_id, Requirement.project_id == project_id)))
    await db.execute(delete(Link).where(and_(
        Link.project_id == project_id,
        or_(Link.source_id == req_id, Link.target_id == req_id)
    )))
    await experiments_crud.mark_experiments_outdated(db, project_id)
    await db.commit()
    return {"message": "Requirement and its links deleted"}
