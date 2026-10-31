from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List, Optional
import json
from pathlib import Path
from database import get_db
from schemas import schemas
from models.models import Requirement, Link
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_, delete
from crud import projects as projects_crud
from crud import requirements as requirements_crud
from crud import tracing_runs as tracing_runs_crud

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("/", response_model=schemas.ProjectOut)
async def create_project(
    project: schemas.ProjectCreate, db: AsyncSession = Depends(get_db)
):
    return await projects_crud.create_project(db, project.name, project.description)


@router.get("/", response_model=List[schemas.ProjectOut])
async def get_projects(db: AsyncSession = Depends(get_db)):
    return await projects_crud.get_projects(db)


@router.get("/{project_id}", response_model=schemas.ProjectOut)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=schemas.ProjectOut)
async def update_project(
    project_id: str,
    project_update: schemas.ProjectCreate,
    db: AsyncSession = Depends(get_db),
):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    project.name = project_update.name
    project.description = project_update.description
    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}")
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    await projects_crud.delete_project(db, project_id)
    return {"message": "Project and all associated data deleted"}


@router.post("/{project_id}/requirements", response_model=schemas.RequirementOut)
async def add_requirement_manual(
    project_id: str,
    requirement: schemas.RequirementBase,
    db: AsyncSession = Depends(get_db),
):
    project = await projects_crud.get_project(db, project_id)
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
        structured_data=requirement.structured_data,
    )


async def import_dataset_dict(
    project_id: str, data: dict, db: AsyncSession, filename: str = "dataset.json"
):
    req_items = data.get("requirements") or []
    if not req_items:
        raise HTTPException(
            status_code=400, detail="No requirements found in JSON dataset"
        )

    from logic.structuring import extract_all_variants

    existing_reqs = await requirements_crud.get_requirements(db, project_id)
    existing_cids = {r.custom_id for r in existing_reqs}

    req_models = []
    seen_in_batch = set()
    components_found = set()

    for item in req_items:
        cid = str(
            item.get("id")
            or item.get("custom_id")
            or f"REQ-{len(seen_in_batch) + 1:03d}"
        )
        if cid in existing_cids or cid in seen_in_batch:
            idx = 2
            cand = f"{cid}_{idx}"
            while cand in existing_cids or cand in seen_in_batch:
                idx += 1
                cand = f"{cid}_{idx}"
            cid = cand

        seen_in_batch.add(cid)
        comp = item.get("component") or "Загальні"
        components_found.add(comp)

        aoc = item.get("aoc")
        rae = item.get("rae")
        if aoc or rae:
            struct_payload = {"aoc": aoc, "rae": rae}
            structured_json = json.dumps(struct_payload, ensure_ascii=False)
        else:
            extracted = extract_all_variants(item.get("text", ""))
            structured_json = json.dumps(extracted, ensure_ascii=False)

        req_models.append(
            Requirement(
                custom_id=cid,
                text=item.get("text", ""),
                project_id=project_id,
                file_name=filename,
                component=comp,
                structured_data=structured_json,
                category=item.get("category", "Functional"),
                priority=item.get("priority", "Medium"),
                version=item.get("version", "1.0.0"),
            )
        )

    db.add_all(req_models)
    await db.flush()

    gt_pairs = data.get("ground_truth_pairs") or []
    gt_links_added = 0
    if gt_pairs:
        all_reqs = await requirements_crud.get_requirements(db, project_id)
        cid_to_id = {r.custom_id: r.id for r in all_reqs}

        gt_models = []
        seen_pairs = set()
        for pair in gt_pairs:
            if len(pair) >= 2:
                s_cid, t_cid = str(pair[0]), str(pair[1])
                s_id = cid_to_id.get(s_cid)
                t_id = cid_to_id.get(t_cid)
                if s_id and t_id and s_id != t_id:
                    canon = tuple(sorted([s_id, t_id]))
                    if canon not in seen_pairs:
                        seen_pairs.add(canon)
                        gt_models.append(
                            Link(
                                source_id=s_id,
                                target_id=t_id,
                                similarity_score=1.0,
                                method="Manual",
                                is_manual=True,
                                is_applied=True,
                                project_id=project_id,
                                tracing_run_id=None,
                            )
                        )
        if gt_models:
            db.add_all(gt_models)
            gt_links_added = len(gt_models)

    await db.commit()

    return {
        "message": f"Успішно імпортовано {len(req_models)} вимог та {gt_links_added} еталонних зв'язків (Ground Truth)",
        "count": len(req_models),
        "components": list(components_found),
        "ground_truth_count": gt_links_added,
    }


@router.post("/{project_id}/upload")
async def upload_artifacts(
    project_id: str, file: UploadFile = File(...), db: AsyncSession = Depends(get_db)
):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    content = await file.read()
    filename = file.filename or "uploaded.txt"

    is_json = filename.lower().endswith(".json")
    if not is_json:
        sample = content.strip()[:1]
        if sample in (b"{", b"["):
            is_json = True

    if is_json:
        try:
            data = json.loads(content.decode("utf-8-sig"))
        except Exception:
            try:
                data = json.loads(content.decode("utf-8"))
            except Exception as e:
                raise HTTPException(
                    status_code=400, detail=f"Failed to parse JSON file: {str(e)}"
                )
        if isinstance(data, list):
            data = {"requirements": data}
        return await import_dataset_dict(project_id, data, db, filename=filename)

    from logic.importer import parse_requirements_file_content

    try:
        parsed_items = parse_requirements_file_content(content, filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=400, detail=f"Failed to parse requirements file: {str(e)}"
        )

    if not parsed_items:
        raise HTTPException(
            status_code=400, detail="No requirements found in uploaded file"
        )

    existing_reqs = await requirements_crud.get_requirements(db, project_id)
    existing_cids = {r.custom_id for r in existing_reqs}

    req_models = []
    seen_in_batch = set()
    components_found = set()

    for item in parsed_items:
        cid = item["custom_id"]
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

        req_models.append(
            Requirement(
                custom_id=cid,
                text=item["text"],
                project_id=project_id,
                file_name=filename,
                component=comp,
                structured_data=item["structured_data"],
                category=item.get("category", "Functional"),
                priority=item.get("priority", "Medium"),
                version="1.0.0",
            )
        )

    db.add_all(req_models)
    await db.commit()

    return {
        "message": f"Successfully uploaded {len(req_models)} requirements across {len(components_found)} components",
        "count": len(req_models),
        "components": list(components_found),
        "ground_truth_count": 0,
    }


@router.post("/{project_id}/load-preset")
async def load_preset_dataset(
    project_id: str,
    preset_name: str = "dataset_m",
    replace_existing: bool = True,
    db: AsyncSession = Depends(get_db),
):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    data_dir = Path(__file__).resolve().parent.parent / "experiments" / "data"
    filename_map = {
        "dataset_m": "dataset_m.json",
        "dataset_s": "dataset_s.json",
        "dataset_l": "dataset_l.json",
        "dataset_rent": "dataset_rent.json",
        "dataset_eng": "dataset_eng.json",
    }
    target_file = filename_map.get(preset_name.lower())
    if not target_file:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown preset {preset_name}. Available: {list(filename_map.keys())}",
        )

    filepath = data_dir / target_file
    if not filepath.exists():
        raise HTTPException(
            status_code=404, detail=f"Preset file {target_file} not found"
        )

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    if replace_existing:
        await db.execute(
            delete(Requirement).where(Requirement.project_id == project_id)
        )
        await db.execute(
            delete(Link).where(
                and_(Link.project_id == project_id, Link.tracing_run_id == None)
            )
        )
        await db.commit()

    return await import_dataset_dict(project_id, data, db, filename=target_file)


@router.get("/{project_id}/ground-truth")
async def get_ground_truth_status(project_id: str, db: AsyncSession = Depends(get_db)):
    gt_res = await db.execute(
        select(Link).where(
            and_(
                Link.project_id == project_id,
                Link.tracing_run_id == None,
                Link.is_manual == True,
            )
        )
    )
    gt_links = gt_res.scalars().all()
    return {"has_ground_truth": len(gt_links) > 0, "count": len(gt_links)}


@router.get("/{project_id}/requirements", response_model=List[schemas.RequirementOut])
async def get_requirements(project_id: str, db: AsyncSession = Depends(get_db)):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return await requirements_crud.get_requirements(db, project_id)


@router.put(
    "/{project_id}/requirements/{req_id}", response_model=schemas.RequirementOut
)
async def update_requirement(
    project_id: str,
    req_id: str,
    req_update: schemas.RequirementUpdate,
    db: AsyncSession = Depends(get_db),
):
    project = await projects_crud.get_project(db, project_id)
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
        priority=req_update.priority,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Requirement not found")
    return updated


@router.delete("/{project_id}/requirements")
async def delete_all_requirements(project_id: str, db: AsyncSession = Depends(get_db)):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    await requirements_crud.delete_all_requirements(db, project_id)
    return {"message": "All requirements and their links deleted"}


@router.delete("/{project_id}/requirements/batch")
async def delete_requirements_batch(
    project_id: str, req_ids: List[str], db: AsyncSession = Depends(get_db)
):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    await db.execute(
        delete(Requirement).where(
            and_(Requirement.id.in_(req_ids), Requirement.project_id == project_id)
        )
    )
    await db.execute(
        delete(Link).where(
            and_(
                Link.project_id == project_id,
                or_(Link.source_id.in_(req_ids), Link.target_id.in_(req_ids)),
            )
        )
    )
    await tracing_runs_crud.mark_tracing_runs_outdated(db, project_id)
    await db.commit()
    return {"message": f"Deleted {len(req_ids)} requirements and their links"}


@router.delete("/{project_id}/requirements/{req_id}")
async def delete_requirement(
    project_id: str, req_id: str, db: AsyncSession = Depends(get_db)
):
    project = await projects_crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    req_res = await db.execute(
        select(Requirement).where(
            and_(Requirement.id == req_id, Requirement.project_id == project_id)
        )
    )
    req = req_res.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")

    await db.execute(
        delete(Requirement).where(
            and_(Requirement.id == req_id, Requirement.project_id == project_id)
        )
    )
    await db.execute(
        delete(Link).where(
            and_(
                Link.project_id == project_id,
                or_(Link.source_id == req_id, Link.target_id == req_id),
            )
        )
    )
    await tracing_runs_crud.mark_tracing_runs_outdated(db, project_id)
    await db.commit()
    return {"message": "Requirement and its links deleted"}
