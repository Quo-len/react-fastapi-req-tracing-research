import pytest

@pytest.mark.asyncio
async def test_health_and_defaults(async_client):
    res = await async_client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    from logic import core_tracing
    assert data["model_loaded"] is (core_tracing._SHARED_BERT_MODEL is not None)
    assert "MiniLM" in data["model_name"]

    res_def = await async_client.get("/config/defaults")
    assert res_def.status_code == 200
    defaults = res_def.json()
    assert defaults["alpha"] == 0.60
    assert defaults["tau"] == 0.42
    assert "hybrid" in defaults["methods"]

@pytest.mark.asyncio
async def test_datasets_metadata_and_requirements(async_client):
    res = await async_client.get("/datasets")
    assert res.status_code == 200
    datasets = res.json()
    ids = {d["id"] for d in datasets}
    assert {"S", "M", "Eng", "Rent", "L"}.issubset(ids)

    # Eng cannot be prepared
    eng_meta = next(d for d in datasets if d["id"] == "Eng")
    assert "auto" in eng_meta["modes"]
    assert "prepared" not in eng_meta["modes"]

    # Requesting Eng + prepared must return 400 with specific Ukrainian explanation
    res_err = await async_client.get("/datasets/Eng/requirements?mode=prepared")
    assert res_err.status_code == 400
    assert "комбінація Eng + prepared недоступна" in res_err.json()["detail"]

    # Requirements for dataset S
    res_s = await async_client.get("/datasets/S/requirements?mode=prepared")
    assert res_s.status_code == 200
    reqs = res_s.json()
    assert len(reqs) == 20
    assert reqs[0]["custom_id"] == "REQ-S-01"
    assert reqs[0]["aoc"] is not None

@pytest.mark.asyncio
async def test_lab_run_metrics_dataset_s(async_client):
    payload = {
        "dataset": "S",
        "mode": "prepared",
        "methods": ["tfidf", "bert", "hybrid"],
        "alpha": 0.60,
        "tau": 0.40,
        "tau_mode": "manual"
    }
    res = await async_client.post("/lab/run", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert len(data["results"]) == 3
    hybrid_res = next(r for r in data["results"] if r["method"] == "hybrid")
    assert hybrid_res["f1"] > 0.0
    assert hybrid_res["precision"] > 0.0
    assert hybrid_res["recall"] > 0.0
    assert hybrid_res["tp"] > 0

    # Verify run is persisted in /runs
    res_runs = await async_client.get("/runs?dataset=S")
    assert res_runs.status_code == 200
    saved_runs = res_runs.json()
    assert len(saved_runs) >= 3

    # All methods of one launch share the batch id returned as run_id
    batch = [r for r in saved_runs if r["batch_id"] == data["run_id"]]
    assert sorted(r["method"] for r in batch) == ["bert", "hybrid", "tfidf"]
    assert all(list(r["metrics"]).count("fdr") == 1 for r in batch)

@pytest.mark.asyncio
async def test_impact_analysis_ida_ssr(async_client):
    payload = {
        "scenario_id": "scenario-new-01",
        "type": "add",
        "component": "Автентифікація та доступ",
        "text": "Система повинна вимагати підтвердження через 2FA перед експортом конфіденційного звіту матриці або зміною ролей проекту.",
        "dataset": "M",
        "mode": "prepared",
        "methods": ["hybrid"],
        "alpha": 0.60,
        "tau": 0.42
    }
    res = await async_client.post("/impact/run", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["has_ground_truth"] is True
    assert len(data["methods"]) == 1
    m = data["methods"][0]
    # Must report IDA, SSR and precision together
    assert m["ida"] is not None
    assert m["ida"] > 0.5  # Detects at least 60% of impact targets
    # Prepared scenario fields select 31/60 candidates; SSR measures count reduction.
    assert m["ssr"] == round(100 * (1 - m["candidates_count"] / m["total_requirements"]), 1)
    assert m["precision"] is not None
    assert m["precision"] > 0.0


@pytest.mark.asyncio
async def test_run_export_detail_and_delete(async_client):
    response = await async_client.post("/lab/run", json={"dataset": "S", "mode": "prepared", "methods": ["tfidf"], "tau": 0.4})
    assert response.status_code == 200
    runs = (await async_client.get("/runs?dataset=S&method=tfidf")).json()
    run_id = runs[0]["id"]
    assert (await async_client.get(f"/runs/{run_id}")).json()["method"] == "tfidf"
    exported = await async_client.get("/runs/export")
    assert exported.status_code == 200
    assert "text/csv" in exported.headers["content-type"]
    assert run_id in exported.text
    assert (await async_client.delete(f"/runs/{run_id}")).status_code == 200
    assert (await async_client.get(f"/runs/{run_id}")).status_code == 404


@pytest.mark.asyncio
async def test_impact_custom_structure_and_modify_denominator(async_client):
    scenarios = (await async_client.get("/impact/scenarios")).json()
    scenario = next(s for s in scenarios if s["type"] == "modify")
    payload = {"scenario_id": scenario["id"], "type": "modify", "target_requirement_id": scenario["target_requirement_id"], "text": scenario["text"], "component": scenario["component"], "dataset": "M", "methods": ["aoc"], "aoc": {"action": "", "object": "", "condition": ""}, "guard_link_enabled": False}
    response = await async_client.post("/impact/run", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["extracted_aoc"] == payload["aoc"]
    assert data["candidate_method"] == "aoc"
    assert data["methods"][0]["total_requirements"] == 59
    assert all(c["id"] != scenario["target_requirement_id"] for c in data["candidates"])
    payload["text"] = "A different custom requirement"
    custom = (await async_client.post("/impact/run", json=payload)).json()
    assert custom["has_ground_truth"] is False
    assert custom["methods"][0]["ida"] is None


def test_transfer_uses_auto_targets_and_benchmark_resolves_methods(monkeypatch):
    import numpy as np
    from types import SimpleNamespace
    from routers import lab
    from services.jobs import BackgroundJob
    from schemas.lab_schemas import JobResponse
    calls = []
    def load(dataset, mode):
        calls.append((dataset, mode))
        return [SimpleNamespace(id="A"), SimpleNamespace(id="B")], [("A", "B")]
    monkeypatch.setattr(lab, "load_dataset_bundle", load)
    monkeypatch.setattr(lab, "get_similarity_matrix", lambda *args: (np.array([[1., .8], [.8, 1.]]), 0))
    transfer = lab._execute_transfer_job(BackgroundJob("transfer"), "M", "auto", ["Rent", "Eng"], ["tfidf"], .6)
    assert ("Rent", "auto") in calls and ("Eng", "auto") in calls
    assert transfer["rows"][0]["targets"]["Rent"]["mode"] == "auto"
    import logic.core_tracing as core
    import logic.tracing as tracing
    measured = []
    monkeypatch.setattr(tracing, "get_bert_model", lambda: object())
    monkeypatch.setattr(core, "compute_pairwise_matrix", lambda *args, **kwargs: measured.append(kwargs["method"]))
    benchmark = lab._execute_benchmark_job(BackgroundJob("benchmark"), [2], 2, ["tfidf", "bert", "hybrid"])
    assert measured == [lab.METHOD_MAP[m] for m in ["tfidf", "bert", "hybrid"] for _ in range(2)]
    job = BackgroundJob("benchmark")
    job.complete(benchmark)
    assert JobResponse(**job.to_dict()).result.table[0].pairs == 1
