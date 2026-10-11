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
from datetime import datetime
import re

router = APIRouter(prefix="/projects", tags=["projects"])

@router.post("/", response_model=schemas.ProjectOut)
async def create_project(project: schemas.ProjectCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    return await projects_crud.create_project(db, project.name, project.description, current_user.id)

@router.post("/preset/{preset_name}", response_model=schemas.ProjectOut)
async def create_preset_project(preset_name: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Ініціалізація еталонного наукового проєкту (Ground Truth) з каліброваного набору."""
    import os, json
    
    file_map = {
        "dataset-m": "dataset_m.json",
        "dataset-s": "dataset_s.json",
        "dataset-eng": "dataset_eng.json",
        "dataset-rent": "dataset_rent.json"
    }
    filename = file_map.get(preset_name.lower())
    if not filename:
        raise HTTPException(status_code=400, detail="Невідомий пресет. Доступні: dataset-m, dataset-s, dataset-eng, dataset-rent")
        
    preset_path = os.path.join(os.path.dirname(__file__), "..", "experiments", "data", filename)
    if not os.path.exists(preset_path):
        raise HTTPException(status_code=404, detail="Файл даних бенчмарку не знайдено")
        
    with open(preset_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    p_title = data.get("metadata", {}).get("title") or data.get("name") or f"Бенчмарк {preset_name.upper()}"
    p_desc = data.get("metadata", {}).get("description") or data.get("description") or "Еталонний набір вимог з розміткою Ground Truth"
    
    project = await projects_crud.create_project(db, p_title, p_desc, current_user.id)
    
    cid_to_req = {}
    db_reqs = []
    for r in data.get("requirements", []):
        cid = r.get("id")
        text = r.get("text", "")
        comp = r.get("component") or "Functional"
        
        struct = {}
        if "aoc" in r: struct["aoc"] = r["aoc"]
        if "rae" in r: struct["rae"] = r["rae"]
        struct_json = json.dumps(struct, ensure_ascii=False) if struct else None
        
        req = Requirement(
            custom_id=cid,
            text=text,
            project_id=project.id,
            file_name=filename,
            category=comp,
            priority="Medium",
            structured_data=struct_json
        )
        db_reqs.append(req)
        
    db.add_all(db_reqs)
    await db.flush()
    
    for req in db_reqs:
        cid_to_req[req.custom_id] = req
        
    gt_pairs = data.get("ground_truth_pairs", [])
    db_links = []
    seen = set()
    for pair in gt_pairs:
        if len(pair) == 2:
            u_id, v_id = pair[0], pair[1]
            u_req = cid_to_req.get(u_id)
            v_req = cid_to_req.get(v_id)
            if u_req and v_req:
                norm = (min(u_req.id, v_req.id), max(u_req.id, v_req.id))
                if norm not in seen:
                    seen.add(norm)
                    db_links.append(Link(
                        source_id=u_req.id,
                        target_id=v_req.id,
                        similarity_score=1.0,
                        method="Ground Truth",
                        project_id=project.id,
                        is_manual=True,
                        experiment_id=None
                    ))
                    
    if db_links:
        db.add_all(db_links)
        
    await db.commit()
    await db.refresh(project)
    return project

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
        requirement.file_name,
        category=requirement.category,
        priority=requirement.priority
    )

@router.post("/{project_id}/upload")
async def upload_artifacts(project_id: str, file: UploadFile = File(...), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = content.decode("cp1251")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Cannot read file. Please use UTF-8 or CP1251 encoding")

    # Якщо завантажено файл JSON бенчмарку (наприклад, dataset_m.json або експорт)
    if file.filename.endswith(".json") or text.strip().startswith("{"):
        import json
        try:
            data = json.loads(text)
            reqs_data = data.get("requirements", [])
            cid_to_req = {}
            db_reqs = []
            for r in reqs_data:
                cid = r.get("id") or f"REQ-{len(db_reqs)+1:03d}"
                r_text = r.get("text", "")
                comp = r.get("component") or "Functional"
                struct = {}
                if "aoc" in r: struct["aoc"] = r["aoc"]
                if "rae" in r: struct["rae"] = r["rae"]
                struct_json = json.dumps(struct, ensure_ascii=False) if struct else None
                req = Requirement(
                    custom_id=cid,
                    text=r_text,
                    project_id=project_id,
                    file_name=file.filename,
                    category=comp,
                    priority="Medium",
                    structured_data=struct_json
                )
                db_reqs.append(req)
                
            if db_reqs:
                db.add_all(db_reqs)
                await db.flush()
                for req in db_reqs:
                    cid_to_req[req.custom_id] = req
                    
            gt_pairs = data.get("ground_truth_pairs", [])
            db_links = []
            seen = set()
            for pair in gt_pairs:
                if len(pair) == 2:
                    u_id, v_id = pair[0], pair[1]
                    u_req = cid_to_req.get(u_id)
                    v_req = cid_to_req.get(v_id)
                    if u_req and v_req:
                        norm = (min(u_req.id, v_req.id), max(u_req.id, v_req.id))
                        if norm not in seen:
                            seen.add(norm)
                            db_links.append(Link(
                                source_id=u_req.id,
                                target_id=v_req.id,
                                similarity_score=1.0,
                                method="Ground Truth",
                                project_id=project_id,
                                is_manual=True,
                                experiment_id=None
                            ))
            if db_links:
                db.add_all(db_links)
            await db.commit()
            return {"message": f"Успішно імпортовано {len(db_reqs)} вимог та {len(db_links)} еталонних зв'язків (Ground Truth)"}
        except json.JSONDecodeError:
            pass

    lines = text.split("\n")
    reqs = []
    
    all_reqs = await requirements_crud.get_requirements(db, project_id)
    req_count = len(all_reqs)
    
    id_pattern = re.compile(r'^([A-Z\u0400-\u04FF]+-\d+|\d+)\s*[:.]?\s*(.*)$', re.IGNORECASE)
    
    current_id = ""
    current_text = ""
    
    def get_req_batch():
        nonlocal req_count
        if current_text.strip():
            req_count += 1
            cid = current_id if current_id else f"REQ-{req_count:03d}"
            from logic.structuring import structure_requirement
            structured = structure_requirement(current_text.strip())
            return Requirement(
                custom_id=cid,
                text=current_text.strip(),
                project_id=project_id,
                file_name=file.filename,
                structured_data=structured,
                category="Functional",
                priority="Medium"
            )
        return None

    for line in lines:
        line = line.strip()
        if not line:
            r = get_req_batch()
            if r: reqs.append(r)
            current_id = ""; current_text = ""
            continue
            
        match = id_pattern.match(line)
        if match:
            r = get_req_batch()
            if r: reqs.append(r)
            current_id = match.group(1).upper()
            current_text = match.group(2)
        else:
            if not current_text:
                current_text = line
            else:
                current_text += " " + line
                
    r = get_req_batch()
    if r: reqs.append(r)
        
    if reqs:
        db.add_all(reqs)
        await db.commit()
    
    return {"message": f"Successfully uploaded {len(reqs)} requirements"}

@router.get("/{project_id}/requirements", response_model=List[schemas.RequirementOut])
async def get_requirements(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    return await requirements_crud.get_requirements(db, project_id)

@router.put("/{project_id}/requirements/{req_id}", response_model=schemas.RequirementOut)
async def update_requirement(project_id: str, req_id: str, req_update: schemas.RequirementBase, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    req_result = await db.execute(select(Requirement).where(and_(Requirement.id == req_id, Requirement.project_id == project_id)))
    req = req_result.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
        
    req.text = req_update.text
    req.custom_id = req_update.custom_id
    await db.commit()
    await db.refresh(req)
    return req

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
        
    await db.execute(delete(Requirement).where(and_(Requirement.id.in_(req_ids), Requirement.project_id == project_id)))
    await db.execute(delete(Link).where(or_(Link.source_id.in_(req_ids), Link.target_id.in_(req_ids))))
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
        
    await db.execute(delete(Requirement).where(Requirement.id == req_id))
    await db.execute(delete(Link).where(or_(Link.source_id == req_id, Link.target_id == req_id)))
    await db.commit()
    return {"message": "Requirement and its links deleted"}
