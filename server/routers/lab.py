import json
import time
import os
import io
import csv
from typing import List, Dict, Optional, Any
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete

from database import get_db
from models.models import Run
from schemas.lab_schemas import (
    HealthResponse,
    ConfigDefaultsResponse,
    DatasetMetaOut,
    RequirementDetailOut,
    RequirementPatchIn,
    TraceLinkOut,
    MethodRunResult,
    LabRunRequest,
    LabRunResponse,
    CalibrateCurvePoint,
    CalibrateResponse,
    SweepRequest,
    TransferRequest,
    ImpactScenarioOut,
    ImpactCandidateOut,
    ImpactMethodResult,
    ImpactRunRequest,
    ImpactRunResponse,
    BenchmarkRequest,
    JobResponse,
    RunOut,
)
from services.cache import (
    get_datasets_metadata,
    load_dataset_bundle,
    get_similarity_matrix,
    invalidate_dataset_cache,
    DATASET_META,
    DATA_DIR,
    METHOD_MAP,
    is_matrix_cached,
)
from services.jobs import create_job, get_job, BackgroundJob
from logic.core_tracing import normalize_pair, evaluate_impact_directional
from logic.structuring import AOCExtractor, RAEExtractor

router = APIRouter(prefix="", tags=["lab"])

# -----------------------------------------------------------------------------
# 1. System Health & Configuration Defaults
# -----------------------------------------------------------------------------

@router.get("/health", response_model=HealthResponse)
async def get_health():
    from logic import core_tracing
    return HealthResponse(
        status="ok",
        model_loaded=core_tracing._SHARED_BERT_MODEL is not None,
        model_name="paraphrase-multilingual-MiniLM-L12-v2"
    )

@router.get("/config/defaults", response_model=ConfigDefaultsResponse)
async def get_config_defaults():
    return ConfigDefaultsResponse()

# -----------------------------------------------------------------------------
# 2. Datasets & Requirements Inspection
# -----------------------------------------------------------------------------

@router.get("/datasets", response_model=List[DatasetMetaOut])
async def list_datasets():
    return get_datasets_metadata()

@router.get("/datasets/{dataset_id}/requirements", response_model=List[RequirementDetailOut])
async def get_dataset_requirements(dataset_id: str, mode: str = "prepared"):
    reqs, _ = load_dataset_bundle(dataset_id, mode)
    return [
        RequirementDetailOut(
            id=r.id,
            custom_id=r.id,
            component=r.component,
            text=r.text,
            aoc=r.aoc,
            rae=r.rae,
            is_auto_extracted=(mode == "auto")
        )
        for r in reqs
    ]

@router.patch("/datasets/{dataset_id}/requirements/{req_id}", response_model=RequirementDetailOut)
async def patch_dataset_requirement(dataset_id: str, req_id: str, patch: RequirementPatchIn, mode: str = "prepared"):
    reqs, _ = load_dataset_bundle(dataset_id, mode)
    target = next((r for r in reqs if r.id == req_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Вимогу '{req_id}' не знайдено.")

    if patch.text is not None:
        target.text = patch.text
    if patch.component is not None:
        target.component = patch.component
    if patch.aoc is not None:
        target.aoc = patch.aoc
    if patch.rae is not None:
        target.rae = patch.rae

    invalidate_dataset_cache(dataset_id, mode)

    return RequirementDetailOut(
        id=target.id,
        custom_id=target.id,
        component=target.component,
        text=target.text,
        aoc=target.aoc,
        rae=target.rae,
        is_auto_extracted=False
    )

# -----------------------------------------------------------------------------
# 3. Scenario 1: Lab Tracing Execution & Calibration
# -----------------------------------------------------------------------------

def evaluate_predictions_at_tau(matrix: np.ndarray, req_ids: List[str], tau: float, gt_pairs: List[Tuple[str, str]]):
    n = len(req_ids)
    pred_pairs = set()
    links = []

    normalized_gt = {normalize_pair(u, v) for u, v in gt_pairs}

    for i in range(n):
        for j in range(i + 1, n):
            score = float(matrix[i, j])
            pair = normalize_pair(req_ids[i], req_ids[j])
            is_gt = pair in normalized_gt
            if score >= tau:
                pred_pairs.add(pair)
                links.append(TraceLinkOut(
                    source_id=req_ids[i],
                    target_id=req_ids[j],
                    score=round(score, 3),
                    in_ground_truth=is_gt
                ))

    tp = len(pred_pairs.intersection(normalized_gt))
    fp = len(pred_pairs.difference(normalized_gt))
    fn = len(normalized_gt.difference(pred_pairs))

    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
    fdr = fp / (tp + fp) if (tp + fp) > 0 else 0.0

    return tp, fp, fn, prec, rec, f1, fdr, links

def calibrate_method_threshold(matrix: np.ndarray, req_ids: List[str], gt_pairs: List[Tuple[str, str]]):
    taus = [round(t, 2) for t in np.arange(0.10, 0.95, 0.05)]
    best_tau = 0.40
    best_f1 = -1.0
    points = []

    for t in taus:
        tp, fp, fn, prec, rec, f1, fdr, links = evaluate_predictions_at_tau(matrix, req_ids, t, gt_pairs)
        points.append(CalibrateCurvePoint(
            tau=t,
            precision=round(prec, 3),
            recall=round(rec, 3),
            f1=round(f1, 3),
            fdr=round(fdr, 3),
            n_links=len(links)
        ))
        if f1 > best_f1:
            best_f1 = f1
            best_tau = t

    return best_tau, best_f1, points

@router.post("/lab/run", response_model=LabRunResponse)
async def run_lab_experiment(payload: LabRunRequest, db: AsyncSession = Depends(get_db)):
    started = time.perf_counter()
    reqs, gt_pairs = load_dataset_bundle(payload.dataset, payload.mode)
    if DATASET_META[payload.dataset]["is_benchmark_only"]:
        raise HTTPException(status_code=422, detail="Набір L призначений лише для вимірювання швидкодії.")
    req_ids = [r.id for r in reqs]

    results: List[MethodRunResult] = []
    all_links: List[TraceLinkOut] = []
    primary_matrix: Optional[Dict[str, Any]] = None

    import uuid
    run_batch_id = str(uuid.uuid4())

    candidate_method = "hybrid" if "hybrid" in payload.methods else payload.methods[0]
    for method in dict.fromkeys(payload.methods):
        cache_hit = is_matrix_cached(payload.dataset, payload.mode, method, payload.alpha)
        matrix, runtime_ms = get_similarity_matrix(payload.dataset, payload.mode, method, payload.alpha)

        if payload.tau_mode == "calibrated" and gt_pairs:
            effective_tau, _, _ = calibrate_method_threshold(matrix, req_ids, gt_pairs)
            tau_source = "calibrated"
        else:
            effective_tau = payload.tau
            tau_source = "manual"

        tp, fp, fn, prec, rec, f1, fdr, links = evaluate_predictions_at_tau(
            matrix, req_ids, effective_tau, gt_pairs
        )

        res = MethodRunResult(
            method=method,
            tau=effective_tau,
            tau_source=tau_source,
            tp=tp,
            fp=fp,
            fn=fn,
            precision=round(prec, 3),
            recall=round(rec, 3),
            f1=round(f1, 3),
            fdr=round(fdr, 3),
            runtime_ms=round(runtime_ms, 1),
            n_links=len(links),
            cache_hit=cache_hit,
        )
        results.append(res)

        # Save record into runs table
        db_run = Run(
            id=str(uuid.uuid4()),
            batch_id=run_batch_id,
            dataset=payload.dataset,
            mode=payload.mode,
            method=method,
            alpha=payload.alpha if method == "hybrid" else None,
            tau=effective_tau,
            tau_source=tau_source,
            metrics=json.dumps({
                "tp": tp, "fp": fp, "fn": fn,
                "precision": round(prec, 3),
                "recall": round(rec, 3),
                "f1": round(f1, 3),
                "fdr": round(fdr, 3) if fdr is not None else None,
            }),
            runtime_ms=round(runtime_ms, 1),
            n_links=len(links)
        )
        db.add(db_run)

        # Use the first or hybrid method for links view and matrix visualization
        if method == candidate_method:
            all_links = links
            if len(req_ids) <= 60:
                primary_matrix = {
                    "labels": req_ids,
                    "scores": np.round(matrix, 3).tolist()
                }

    await db.commit()

    return LabRunResponse(
        run_id=run_batch_id,
        dataset=payload.dataset,
        mode=payload.mode,
        tau_mode=payload.tau_mode,
        results=results,
        links=all_links,
        matrix=primary_matrix,
        candidate_method=candidate_method,
        runtime_ms=(time.perf_counter() - started) * 1000,
    )

@router.get("/lab/calibrate", response_model=CalibrateResponse)
async def calibrate_lab(
    dataset: str = "M",
    mode: str = "prepared",
    method: str = "hybrid",
    alpha: float = 0.60
):
    reqs, gt_pairs = load_dataset_bundle(dataset, mode)
    req_ids = [r.id for r in reqs]
    matrix, _ = get_similarity_matrix(dataset, mode, method, alpha)

    best_tau, best_f1, points = calibrate_method_threshold(matrix, req_ids, gt_pairs)

    return CalibrateResponse(
        dataset=dataset,
        mode=mode,
        method=method,
        alpha=alpha,
        optimal_tau=best_tau,
        optimal_f1=round(best_f1, 3),
        points=points
    )

# -----------------------------------------------------------------------------
# 4. Background Jobs: Sweep, Transfer, Benchmark
# -----------------------------------------------------------------------------

def _execute_sweep_job(job: BackgroundJob, dataset: str, mode: str, alphas: List[float], taus: List[float]):
    reqs, gt_pairs = load_dataset_bundle(dataset, mode)
    req_ids = [r.id for r in reqs]

    total_steps = len(alphas) * len(taus)
    step = 0

    heatmap = []
    max_f1 = -1.0
    max_cell = None

    for a in alphas:
        row = []
        matrix, _ = get_similarity_matrix(dataset, mode, "hybrid", a)
        for t in taus:
            tp, fp, fn, prec, rec, f1, fdr, _ = evaluate_predictions_at_tau(matrix, req_ids, t, gt_pairs)
            cell = {
                "alpha": round(a, 2),
                "tau": round(t, 2),
                "f1": round(f1, 3),
                "precision": round(prec, 3),
                "recall": round(rec, 3),
            }
            if f1 > max_f1:
                max_f1 = f1
                max_cell = (round(a, 2), round(t, 2))
            row.append(cell)
            step += 1
            job.update_progress(step / total_steps)
        heatmap.append(row)

    return {
        "dataset": dataset,
        "mode": mode,
        "alphas": alphas,
        "taus": taus,
        "heatmap": heatmap,
        "max_f1": round(max_f1, 3),
        "max_cell": max_cell
    }

@router.post("/sweep", response_model=JobResponse)
async def start_sweep(payload: SweepRequest):
    alphas = payload.alphas or [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    taus = payload.taus or [round(t, 2) for t in np.arange(0.10, 0.95, 0.05)]

    job = create_job("sweep", _execute_sweep_job, payload.dataset, payload.mode, alphas, taus)
    return JobResponse(**job.to_dict())

def _execute_transfer_job(job: BackgroundJob, source_ds: str, source_mode: str, target_dss: List[str], methods: List[str], alpha: float, target_mode: str = "auto"):
    src_reqs, src_gt = load_dataset_bundle(source_ds, source_mode)
    src_ids = [r.id for r in src_reqs]

    total = len(methods) * (1 + len(target_dss))
    step = 0

    rows = []
    for method in methods:
        src_matrix, _ = get_similarity_matrix(source_ds, source_mode, method, alpha)
        src_tau, src_f1, _ = calibrate_method_threshold(src_matrix, src_ids, src_gt)
        step += 1
        job.update_progress(step / total)

        target_results = {}
        for tgt in target_dss:
            tgt_mode = "auto" if tgt == "Eng" else target_mode
            tgt_reqs, tgt_gt = load_dataset_bundle(tgt, tgt_mode)
            tgt_ids = [r.id for r in tgt_reqs]
            tgt_matrix, _ = get_similarity_matrix(tgt, tgt_mode, method, alpha)

            tp, fp, fn, prec, rec, f1, fdr, _ = evaluate_predictions_at_tau(tgt_matrix, tgt_ids, src_tau, tgt_gt)
            target_results[tgt] = {
                "mode": tgt_mode,
                "f1": round(f1, 3),
                "precision": round(prec, 3),
                "recall": round(rec, 3)
            }
            step += 1
            job.update_progress(step / total)

        rows.append({
            "method": method,
            "source_tau": src_tau,
            "source_f1": round(src_f1, 3),
            "targets": target_results
        })

    return {
        "source": f"{source_ds}-{source_mode}",
        "rows": rows
    }

@router.post("/transfer", response_model=JobResponse)
async def start_transfer(payload: TransferRequest):
    job = create_job(
        "transfer",
        _execute_transfer_job,
        payload.source_dataset,
        payload.source_mode,
        payload.target_datasets,
        payload.methods,
        payload.alpha,
        payload.target_mode,
    )
    return JobResponse(**job.to_dict())

def _execute_benchmark_job(job: BackgroundJob, sizes: List[int], repeats: int, methods: List[str]):
    l_reqs, _ = load_dataset_bundle("L", "prepared")
    total_steps = len(sizes) * len(methods) * repeats
    step = 0

    from logic.core_tracing import compute_pairwise_matrix
    from logic.tracing import get_bert_model
    bert_model = get_bert_model()

    table = []
    for n in sizes:
        subset = l_reqs[:n]
        n_pairs = n * (n - 1) // 2

        method_stats = {}
        for method in methods:
            times = []
            for _ in range(repeats):
                t0 = time.perf_counter()
                compute_pairwise_matrix(subset, method=METHOD_MAP[method], alpha=0.60, model=bert_model)
                times.append((time.perf_counter() - t0) * 1000.0)
                step += 1
                job.update_progress(step / total_steps)

            method_stats[method] = {
                "mean_ms": round(float(np.mean(times)), 1),
                "std_ms": round(float(np.std(times)), 1),
                "min_ms": round(float(np.min(times)), 1),
                "max_ms": round(float(np.max(times)), 1)
            }

        table.append({
            "n": n,
            "pairs": n_pairs,
            "stats": method_stats
        })

    return {
        "sizes": sizes,
        "repeats": repeats,
        "table": table
    }

@router.post("/benchmark", response_model=JobResponse)
async def start_benchmark(payload: BenchmarkRequest):
    job = create_job("benchmark", _execute_benchmark_job, payload.sizes, payload.repeats, payload.methods)
    return JobResponse(**job.to_dict())

@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_background_job(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Завдання не знайдено.")
    return JobResponse(**job.to_dict())

# -----------------------------------------------------------------------------
# 5. Scenario 2: Requirement Change Impact Analysis
# -----------------------------------------------------------------------------

@router.get("/impact/scenarios", response_model=List[ImpactScenarioOut])
async def list_impact_scenarios():
    scenarios = []
    new_path = os.path.join(DATA_DIR, "new_requirement.json")
    if os.path.exists(new_path):
        with open(new_path, "r", encoding="utf-8") as f:
            d = json.load(f)
            scenarios.append(ImpactScenarioOut(
                id="scenario-new-01",
                type="add",
                title=d["metadata"]["title"],
                description=d["metadata"]["description"],
                target_requirement_id=d["requirement"]["id"],
                component=d["requirement"]["component"],
                text=d["requirement"]["text"],
                has_ground_truth=True,
                expected_impact_count=d["metadata"]["expected_impact_count"]
            ))

    mod_path = os.path.join(DATA_DIR, "modified_requirement.json")
    if os.path.exists(mod_path):
        with open(mod_path, "r", encoding="utf-8") as f:
            d = json.load(f)
            scenarios.append(ImpactScenarioOut(
                id="scenario-mod-s13",
                type="modify",
                title=d["metadata"]["title"],
                description=d["metadata"]["description"],
                target_requirement_id=d["requirement"]["id"],
                component=d["requirement"]["component"],
                text=d["requirement"]["text"],
                has_ground_truth=True,
                expected_impact_count=d["metadata"]["expected_impact_count"]
            ))

    return scenarios

@router.post("/impact/run", response_model=ImpactRunResponse)
async def run_impact_analysis(payload: ImpactRunRequest):
    started = time.perf_counter()
    reqs, _ = load_dataset_bundle(payload.dataset, payload.mode)
    if not payload.text.strip() or not payload.component.strip() or not payload.methods:
        raise HTTPException(status_code=422, detail="Text and at least one method are required")
    if any(m not in {"tfidf", "bert", "aoc", "hybrid"} for m in payload.methods):
        raise HTTPException(status_code=422, detail="Unsupported impact method")
    if payload.type not in {"add", "modify"}:
        raise HTTPException(status_code=422, detail="Invalid impact type")
    if payload.type == "modify" and not any(r.id == payload.target_requirement_id for r in reqs):
        raise HTTPException(status_code=422, detail="Select an existing requirement to modify")
    gt_targets = set()
    has_gt = False
    target_aoc = payload.aoc.model_dump() if payload.aoc is not None else None
    scenario_files = {"scenario-new-01": "new_requirement.json", "scenario-mod-s13": "modified_requirement.json"}
    if payload.scenario_id in scenario_files and payload.dataset == "M":
        with open(os.path.join(DATA_DIR, scenario_files[payload.scenario_id]), encoding="utf-8") as f:
            scenario = json.load(f)
        reference = scenario["requirement"]
        expected_type = "modify" if payload.scenario_id == "scenario-mod-s13" else "add"
        if (payload.text.strip() == reference["text"].strip()
                and payload.component == reference["component"]
                and payload.type == expected_type
                and (payload.type == "add" or payload.target_requirement_id == reference["id"])):
            gt_targets = {pair[1] for pair in scenario["expected_impact_pairs"]}
            has_gt = True
            if payload.mode == "prepared" and target_aoc is None:
                target_aoc = reference.get("aoc")

    aoc_ext = AOCExtractor()
    rae_ext = RAEExtractor()
    extracted_aoc = target_aoc if target_aoc is not None else aoc_ext.extract(payload.text)
    extracted_rae = rae_ext.extract(payload.text)

    method_results = []
    chosen_candidates: List[ImpactCandidateOut] = []
    candidate_method = "hybrid" if "hybrid" in payload.methods else payload.methods[0]

    for method in payload.methods:
        eval_res = evaluate_impact_directional(
            target_text=payload.text,
            target_component=payload.component,
            existing_reqs=reqs,
            threshold=payload.tau,
            alpha=payload.alpha,
            mode=payload.type,
            target_req_id=payload.target_requirement_id,
            target_aoc=extracted_aoc,
            method=METHOD_MAP[method],
            guard_link_enabled=payload.guard_link_enabled,
            guard_link_threshold=payload.guard_link_threshold,
        )

        candidates = eval_res.get("candidates", [])
        cand_ids = {c["custom_id"] for c in candidates}

        tp = len(cand_ids.intersection(gt_targets)) if has_gt else None
        fp = len(cand_ids.difference(gt_targets)) if has_gt else None
        fn = len(gt_targets.difference(cand_ids)) if has_gt else None

        ida = (tp / len(gt_targets)) if (has_gt and len(gt_targets) > 0) else None
        prec = (tp / len(cand_ids)) if (has_gt and len(cand_ids) > 0) else None
        ssr = float(eval_res.get("reduction_percentage", 0.0))

        method_results.append(ImpactMethodResult(
            method=method,
            candidates_count=len(candidates),
            total_requirements=int(eval_res["total_requirements"]),
            ida=round(ida, 3) if ida is not None else None,
            ssr=round(ssr, 1),
            precision=round(prec, 3) if prec is not None else None,
            tp=tp,
            fp=fp,
            fn=fn
        ))

        if method == candidate_method:
            chosen_candidates = []
            for c in candidates:
                cid = c["custom_id"]
                dt = c.get("details", {})
                reasons = []
                if dt.get("guard_link", 0) >= 0.40:
                    reasons.append(f"дія ↔ умова: {dt['guard_link']:.2f}")
                if dt.get("direct_ent", 0) >= 0.40:
                    reasons.append(f"спільний об’єкт: {dt['direct_ent']:.2f}")
                if c.get("bert_score", 0) >= 0.40:
                    reasons.append(f"семантика: {c['bert_score']:.2f}")

                status = "unlabeled"
                if has_gt:
                    status = "tp" if cid in gt_targets else "fp"

                chosen_candidates.append(ImpactCandidateOut(
                    id=str(c["requirement_id"]),
                    custom_id=cid,
                    component=c.get("component") or "Загальні",
                    text=c["text"],
                    score=round(float(c["similarity_score"]), 3),
                    semantic_score=round(float(c.get("bert_score", 0.0)), 3),
                    struct_score=round(float(c.get("struct_score", 0.0)), 3),
                    reasons=reasons,
                    status=status
                ))

    return ImpactRunResponse(
        type=payload.type,
        target_text=payload.text,
        extracted_aoc=extracted_aoc,
        extracted_rae=extracted_rae,
        has_ground_truth=has_gt,
        methods=method_results,
        candidates=sorted(chosen_candidates, key=lambda c: c.score, reverse=True),
        runtime_ms=(time.perf_counter() - started) * 1000,
        candidate_method=candidate_method,
    )

# -----------------------------------------------------------------------------
# 6. Runs History & Journal
# -----------------------------------------------------------------------------

@router.get("/runs", response_model=List[RunOut])
async def list_runs(
    dataset: Optional[str] = None,
    method: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Run).order_by(Run.created_at.desc())
    if dataset:
        stmt = stmt.where(Run.dataset == dataset)
    if method:
        stmt = stmt.where(Run.method == method)

    res = await db.execute(stmt)
    runs = res.scalars().all()
    return [
        RunOut(
            id=r.id,
            batch_id=r.batch_id,
            created_at=r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "",
            dataset=r.dataset,
            mode=r.mode,
            method=r.method,
            alpha=r.alpha,
            tau=r.tau,
            tau_source=r.tau_source,
            model_name=r.model_name,
            metrics=json.loads(r.metrics) if isinstance(r.metrics, str) else r.metrics,
            runtime_ms=r.runtime_ms,
            n_links=r.n_links
        )
        for r in runs
    ]

@router.get("/runs/export")
async def export_runs_csv(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Run).order_by(Run.created_at.desc()))
    runs = res.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Запуск", "Час", "Набір", "Режим", "Метод", "Альфа", "Тау", "Джерело Тау",
        "Модель", "TP", "FP", "FN", "Точність (P)", "Повнота (R)", "F1", "FDR",
        "Час (мс)", "Кількість зв'язків"
    ])

    for r in runs:
        m = json.loads(r.metrics) if isinstance(r.metrics, str) else r.metrics
        writer.writerow([
            r.id,
            r.batch_id or "",
            r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "",
            r.dataset,
            r.mode,
            r.method,
            r.alpha if r.alpha is not None else "",
            r.tau,
            r.tau_source,
            r.model_name,
            m.get("tp", ""),
            m.get("fp", ""),
            m.get("fn", ""),
            m.get("precision", ""),
            m.get("recall", ""),
            m.get("f1", ""),
            m.get("fdr", ""),
            r.runtime_ms,
            r.n_links
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=traceability_runs.csv"}
    )


@router.get("/runs/{run_id}", response_model=RunOut)
async def get_run_detail(run_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Run).where(Run.id == run_id))
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Запис запуску не знайдено.")
    return RunOut(
        id=r.id,
        batch_id=r.batch_id,
        created_at=r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "",
        dataset=r.dataset,
        mode=r.mode,
        method=r.method,
        alpha=r.alpha,
        tau=r.tau,
        tau_source=r.tau_source,
        model_name=r.model_name,
        metrics=json.loads(r.metrics) if isinstance(r.metrics, str) else r.metrics,
        runtime_ms=r.runtime_ms,
        n_links=r.n_links
    )

@router.delete("/runs/{run_id}")
async def delete_run_record(run_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Run).where(Run.id == run_id))
    r = res.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Запис запуску не знайдено.")
    await db.delete(r)
    await db.commit()
    return {"message": "Запис успішно видалено."}

