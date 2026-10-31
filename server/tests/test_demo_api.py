import numpy as np
import pytest
from types import SimpleNamespace


@pytest.mark.asyncio
@pytest.mark.parametrize("hybrid_score", [0.8, 0.1])
async def test_matrix_and_links_share_primary_method(
    async_client, monkeypatch, hybrid_score
):
    from routers import lab

    monkeypatch.setattr(
        lab,
        "load_dataset_bundle",
        lambda *args: (
            [SimpleNamespace(id="A"), SimpleNamespace(id="B")],
            [("A", "B")],
        ),
    )
    monkeypatch.setattr(
        lab,
        "get_similarity_matrix",
        lambda ds, mode, method, alpha: (
            np.array(
                [
                    [0, hybrid_score if method == "hybrid" else 0.6],
                    [hybrid_score if method == "hybrid" else 0.6, 0],
                ]
            ),
            2,
        ),
    )
    for methods in [["tfidf", "hybrid"], ["hybrid", "tfidf"]]:
        response = await async_client.post(
            "/lab/run", json={"methods": methods, "tau": 0.42}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["candidate_method"] == "hybrid"
        assert data["matrix"]["scores"][0][1] == hybrid_score
        assert len(data["links"]) == (1 if hybrid_score >= 0.42 else 0)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "patch",
    [
        {"alpha": -1},
        {"alpha": 1.1},
        {"tau": 2},
        {"methods": []},
        {"methods": ["unknown"]},
        {"tau_mode": "unknown"},
    ],
)
async def test_invalid_lab_parameters(async_client, patch):
    assert (await async_client.post("/lab/run", json=patch)).status_code == 422


@pytest.mark.asyncio
async def test_health_does_not_claim_unloaded_model_is_ready(async_client, monkeypatch):
    from logic import core_tracing

    monkeypatch.setattr(core_tracing, "_SHARED_BERT_MODEL", None)
    assert (await async_client.get("/health")).json()["model_loaded"] is False


@pytest.mark.asyncio
async def test_impact_rejects_invalid_parameters(async_client):
    for patch in [{"alpha": -1}, {"tau": 1.1}, {"component": " "}, {"text": " "}]:
        response = await async_client.post(
            "/impact/run",
            json={"text": "A requirement", "component": "Access", **patch},
        )
        assert response.status_code == 422


@pytest.mark.asyncio
async def test_benchmark_dataset_has_no_lab_quality_metrics(async_client):
    assert (
        await async_client.post("/lab/run", json={"dataset": "L"})
    ).status_code == 422
