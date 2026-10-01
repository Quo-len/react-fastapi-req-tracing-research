from fastapi import APIRouter, Depends, HTTPException
from typing import List
from database import get_db
from schemas import schemas
from models.models import Project, Requirement, Link, Experiment, User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_, delete
from auth import get_current_user
from logic import tracing
from crud import projects as projects_crud
from crud import requirements as requirements_crud
from crud import experiments as experiments_crud
from crud import links as links_crud
from datetime import datetime

router = APIRouter(prefix="/tracing", tags=["tracing"])

def normalize_pair(u, v):
    return (u, v) if u < v else (v, u)

async def calculate_metrics(db: AsyncSession, project_id: str, predicted_links_data: list):
    gt_res = await db.execute(select(Link).where(and_(
        Link.project_id == project_id,
        Link.experiment_id == None,
        Link.is_manual == True
    )))
    gt_links = gt_res.scalars().all()
    
    if not gt_links:
        return 0.0, 0.0, 0.0, 0.0, 0, 0, 0, 0

    gt_set = {normalize_pair(l.source_id, l.target_id) for l in gt_links}
    pred_set = {normalize_pair(str(l["source_id"]), str(l["target_id"])) for l in predicted_links_data}
    
    tp = len(pred_set & gt_set)
    fp = len(pred_set - gt_set)
    fn = len(gt_set - pred_set)
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    fdr = fp / (tp + fp) if (tp + fp) > 0 else 0.0
    
    tn = 0 # Not typically calculated in pairwise retrieval unless total pairs N*(N-1)/2 is known
    # Assuming total possible pairs = N*(N-1)/2
    total_pairs = (len(gt_set) + len(pred_set)) * 10 # rough estimation, or we just pass N
    
    return precision, recall, f1, fdr, tp, fp, fn, tn

@router.post("/{project_id}/run", response_model=schemas.ExperimentOut)
async def run_tracing(project_id: str, method: str, threshold: float, alpha: float = 0.60, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    reqs = await requirements_crud.get_requirements(db, project_id)
    if len(reqs) < 2:
        raise HTTPException(status_code=400, detail="Not enough requirements to trace")
        
    if method == "Lexical":
        links_data, execution_time = tracing.lexical_trace(reqs, threshold)
    elif method == "TF-IDF":
        links_data, execution_time = tracing.tfidf_trace(reqs, threshold)
    elif method == "LSA":
        links_data, execution_time = tracing.lsa_trace(reqs, threshold)
    elif method == "BERT":
        links_data, execution_time = tracing.bert_trace(reqs, threshold)
    elif method == "Structural (AOC)":
        links_data, execution_time = tracing.structural_trace(reqs, threshold)
    elif method == "Structural (RAE)":
        links_data, execution_time = tracing.structural_rae_trace(reqs, threshold)
    elif method == "Hybrid (BERT+AOC)":
        links_data, execution_time = tracing.hybrid_trace(reqs, threshold, alpha)
    else:
        raise HTTPException(status_code=400, detail="Invalid tracing method")
        
    p, r, f1_score, fdr, tp, fp, fn, tn = await calculate_metrics(db, project_id, links_data)
    
    experiment = await experiments_crud.create_experiment(
        db, project_id, method, threshold, execution_time, link_count=len(links_data),
        precision=p, recall=r, f1=f1_score, fdr=fdr, tp=tp, fp=fp, fn=fn, tn=tn
    )
    
    db_links = []
    for link in links_data:
        new_link = Link(
            source_id=str(link["source_id"]),
            target_id=str(link["target_id"]),
            similarity_score=float(link["similarity_score"]),
            method=str(link["method"]),
            experiment_id=experiment.id,
            project_id=project_id,
            is_manual=False
        )
        db_links.append(new_link)
        
    if db_links:
        db.add_all(db_links)
        await db.commit()
            
    setattr(experiment, "links", db_links)
    setattr(experiment, "link_count", len(db_links))
    return experiment

@router.get("/{project_id}/links", response_model=List[schemas.LinkOut])
async def get_links(project_id: str, experiment_id: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return await links_crud.get_links(db, project_id, experiment_id)

@router.post("/{project_id}/links/manual", response_model=schemas.LinkOut)
async def add_manual_link(project_id: str, link: schemas.LinkCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    s_res = await db.execute(select(Requirement).where(and_(Requirement.id == link.source_id, Requirement.project_id == project_id)))
    t_res = await db.execute(select(Requirement).where(and_(Requirement.id == link.target_id, Requirement.project_id == project_id)))
    
    if not s_res.scalars().first() or not t_res.scalars().first():
        raise HTTPException(status_code=404, detail="One or both requirements not found in project")
        
    new_link = Link(
        source_id=link.source_id,
        target_id=link.target_id,
        similarity_score=link.similarity_score,
        method="Manual",
        project_id=project_id,
        is_manual=True,
        is_applied=True
    )
    db.add(new_link)
    await db.commit()
    await db.refresh(new_link)
    return new_link

@router.delete("/{project_id}/links/all")
async def delete_all_links(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Link).where(and_(Link.project_id == project_id, Link.experiment_id == None)))
    await db.commit()
    return {"message": "Project links cleared. Experiment history preserved."}

@router.delete("/{project_id}/links/between")
async def delete_links_between(project_id: str, source_id: str, target_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    condition = or_(
        and_(Link.source_id == source_id, Link.target_id == target_id),
        and_(Link.source_id == target_id, Link.target_id == source_id)
    )
    
    await db.execute(delete(Link).where(and_(Link.project_id == project_id, Link.experiment_id == None, condition)))
    await db.commit()
    return {"message": "Deleted links from project view"}

@router.delete("/{project_id}/links/{link_id}")
async def delete_link(project_id: str, link_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    res = await db.execute(delete(Link).where(and_(Link.id == link_id, Link.project_id == project_id, Link.experiment_id == None)))
    await db.commit()
    
    if res.rowcount == 0:
        res2 = await db.execute(delete(Link).where(and_(Link.id == link_id, Link.project_id == project_id)))
        await db.commit()
        if res2.rowcount == 0:
            raise HTTPException(status_code=404, detail="Link not found")
            
    return {"message": "Link deleted"}

@router.post("/{project_id}/links/{link_id}/accept", response_model=schemas.LinkOut)
async def accept_link(project_id: str, link_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    source_link_res = await db.execute(select(Link).where(and_(Link.id == link_id, Link.project_id == project_id)))
    source_link = source_link_res.scalars().first()
    
    if not source_link:
        raise HTTPException(status_code=404, detail="Link not found")
        
    existing_res = await db.execute(select(Link).where(and_(
        Link.project_id == project_id,
        Link.experiment_id == None,
        Link.source_id == source_link.source_id,
        Link.target_id == source_link.target_id
    )))
    existing = existing_res.scalars().first()
    
    if existing:
        return existing

    new_link = Link(
        source_id=source_link.source_id,
        target_id=source_link.target_id,
        similarity_score=source_link.similarity_score,
        method=source_link.method,
        project_id=project_id,
        experiment_id=None,
        is_manual=False,
        is_applied=True
    )
    db.add(new_link)
    await db.commit()
    await db.refresh(new_link)
    return new_link

@router.post("/{project_id}/experiments/{experiment_id}/apply")
async def apply_experiment(project_id: str, experiment_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Link).where(and_(
        Link.project_id == project_id,
        Link.experiment_id == None,
        Link.is_manual == False
    )))
    await db.commit()
    
    exp_links_res = await db.execute(select(Link).where(and_(Link.experiment_id == experiment_id, Link.project_id == project_id)))
    exp_links = exp_links_res.scalars().all()
    
    cloned_links = []
    for link in exp_links:
        existing_res = await db.execute(select(Link).where(and_(
            Link.project_id == project_id,
            Link.experiment_id == None,
            Link.source_id == link.source_id,
            Link.target_id == link.target_id
        )))
        if existing_res.scalars().first():
            continue

        new_link = Link(
            source_id=link.source_id,
            target_id=link.target_id,
            similarity_score=link.similarity_score,
            method=link.method,
            project_id=project_id,
            experiment_id=None,
            is_manual=False,
            is_applied=True
        )
        cloned_links.append(new_link)
        
    if cloned_links:
        db.add_all(cloned_links)
        await db.commit()
    
    return {"message": f"Applied experiment. {len(cloned_links)} links cloned to project view. Manual links and original history preserved."}

@router.delete("/{project_id}/experiments/all")
async def delete_all_experiments(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Experiment).where(Experiment.project_id == project_id))
    await db.execute(delete(Link).where(and_(Link.project_id == project_id, Link.experiment_id != None)))
    await db.commit()
    return {"message": "All experiments and their historical links deleted"}

@router.delete("/{project_id}/experiments/batch")
async def delete_experiments_batch(project_id: str, experiment_ids: List[str], db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Experiment).where(and_(Experiment.id.in_(experiment_ids), Experiment.project_id == project_id)))
    await db.execute(delete(Link).where(and_(Link.experiment_id.in_(experiment_ids), Link.project_id == project_id)))
    await db.commit()
    
    return {"message": "Selected experiments and their links deleted"}

@router.get("/{project_id}/experiments", response_model=List[schemas.ExperimentOut])
async def get_experiments(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    exps = await experiments_crud.get_experiments(db, project_id)
    
    for exp in exps:
        count_res = await db.execute(select(Link).where(Link.experiment_id == exp.id))
        exp.link_count = len(count_res.scalars().all())
        
    return exps

@router.delete("/{project_id}/experiments/{experiment_id}")
async def delete_experiment(project_id: str, experiment_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    res = await db.execute(delete(Experiment).where(and_(Experiment.id == experiment_id, Experiment.project_id == project_id)))
    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="Experiment not found")
        
@router.post("/{project_id}/batch-run")
async def batch_run_tracing(project_id: str, threshold: float, alpha: float = 0.60, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Runs all available methods for comparison"""
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    
    reqs = await requirements_crud.get_requirements(db, project_id)
    methods = ["TF-IDF", "BERT", "Structural (AOC)", "Structural (RAE)", "Hybrid (BERT+AOC)"]
    summary = []
    
    for m in methods:
        if m == "TF-IDF": links_data, t = tracing.tfidf_trace(reqs, threshold)
        elif m == "BERT": links_data, t = tracing.bert_trace(reqs, threshold)
        elif m == "Structural (AOC)": links_data, t = tracing.structural_trace(reqs, threshold)
        elif m == "Structural (RAE)": links_data, t = tracing.structural_rae_trace(reqs, threshold)
        elif m == "Hybrid (BERT+AOC)": links_data, t = tracing.hybrid_trace(reqs, threshold, alpha)
        else: continue
        
        p, r, f1_score, fdr, tp, fp, fn, tn = await calculate_metrics(db, project_id, links_data)
        experiment = await experiments_crud.create_experiment(
            db, project_id, m, threshold, t, link_count=len(links_data),
            precision=p, recall=r, f1=f1_score, fdr=fdr, tp=tp, fp=fp, fn=fn, tn=tn
        )
        db_links = [Link(
            source_id=str(l["source_id"]), target_id=str(l["target_id"]),
            similarity_score=float(l["similarity_score"]), method=str(l["method"]),
            experiment_id=experiment.id, project_id=project_id
        ) for l in links_data]
        
        if db_links:
            db.add_all(db_links)
            await db.commit()
        
        summary.append({"method": m, "links_found": len(db_links), "time": t, "experiment_id": experiment.id})
        
    return {"message": "Batch run completed", "summary": summary}

@router.get("/{project_id}/impact/{requirement_id}")
async def get_impact_analysis(project_id: str, requirement_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project: raise HTTPException(status_code=404, detail="Project not found")
        
    links_res = await db.execute(select(Link).where(and_(
        Link.project_id == project_id,
        or_(Link.source_id == requirement_id, Link.target_id == requirement_id)
    )))
    links = links_res.scalars().all()
    
    affected_ids = set()
    for l in links:
        affected_ids.add(l.source_id)
        affected_ids.add(l.target_id)
    
    if requirement_id in affected_ids: affected_ids.remove(requirement_id)
    return {"requirement_id": requirement_id, "affected_requirements": list(affected_ids), "links_count": len(links)}

from pydantic import BaseModel
class SimulateRequest(BaseModel):
    text: str
    threshold: float
    alpha: float = 0.60

@router.post("/{project_id}/impact/simulate")
async def simulate_impact(project_id: str, payload: SimulateRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    
    reqs = await requirements_crud.get_requirements(db, project_id)
    if not reqs:
        return {"affected_requirements": [], "reduction_percentage": 0}
        
    dummy_req = Requirement(id="SIMULATED", custom_id="SIM-1", text=payload.text, file_name="sim", project_id=project_id)
    
    all_reqs = reqs + [dummy_req]
    links_data, _ = tracing.hybrid_trace(all_reqs, payload.threshold, payload.alpha)
    
    affected_ids = [str(l["target_id"]) for l in links_data if str(l["source_id"]) == "SIMULATED"] + \
                   [str(l["source_id"]) for l in links_data if str(l["target_id"]) == "SIMULATED"]
                   
    affected_ids = list(set(affected_ids))
    
    total = len(reqs)
    affected = len(affected_ids)
    reduction = ((total - affected) / total * 100) if total > 0 else 0
    
    return {
        "affected_requirements": affected_ids,
        "reduction_percentage": round(reduction, 1),
        "total_requirements": total,
        "affected_count": affected
    }

import os

@router.get("/report/academic")
async def get_academic_report(current_user: User = Depends(get_current_user)):
    report_path = os.path.join("server", "experiments", "results", "EXPERIMENT_RESULTS.md")
    if not os.path.exists(report_path):
        raise HTTPException(status_code=404, detail="Academic report not found")
    with open(report_path, "r", encoding="utf-8") as f:
        content = f.read()
    return {"content": content}


