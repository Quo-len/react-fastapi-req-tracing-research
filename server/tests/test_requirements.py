import json

import pytest
from httpx import AsyncClient


@pytest.fixture
async def project_id(async_client: AsyncClient):
    response = await async_client.post(
        "/projects/", json={"name": "Req Project", "description": "Proj for reqs"}
    )
    return response.json()["_id"]


@pytest.mark.asyncio
async def test_add_requirement_manual(async_client: AsyncClient, project_id: str):
    response = await async_client.post(
        f"/projects/{project_id}/requirements",
        json={
            "custom_id": "REQ-001",
            "text": "The system shall test requirements.",
            "file_name": "manual",
            "category": "Functional",
            "priority": "High",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["custom_id"] == "REQ-001"
    assert data["text"] == "The system shall test requirements."


@pytest.mark.asyncio
async def test_upload_requirements_file(async_client: AsyncClient, project_id: str):
    file_content = (
        b"REQ-1: The user shall be able to login.\nREQ-2: The system shall be fast."
    )
    files = {"file": ("reqs.txt", file_content, "text/plain")}

    response = await async_client.post(f"/projects/{project_id}/upload", files=files)
    assert response.status_code == 200
    assert "Successfully uploaded 2 requirements" in response.json()["message"]

    response2 = await async_client.get(f"/projects/{project_id}/requirements")
    assert response2.status_code == 200
    reqs = response2.json()
    assert len(reqs) == 2
    assert reqs[0]["custom_id"] == "REQ-1"
    assert reqs[1]["custom_id"] == "REQ-2"


@pytest.mark.asyncio
async def test_import_resolves_existing_and_batch_ids(async_client, project_id):
    url = f"/projects/{project_id}"
    text = b"REQ-1: The system shall log in.\nREQ-1_2: The system shall log out."
    assert (
        await async_client.post(f"{url}/upload", files={"file": ("reqs.txt", text)})
    ).status_code == 200

    structure = {"aoc": {"action": "save"}, "rae": None}
    data = {
        "requirements": [
            {"id": "REQ-1", "text": "Save", "version": "2.0.0", **structure},
            {"id": "REQ-1", "text": "Load"},
            {"text": "Delete"},
        ],
        "ground_truth_pairs": [["REQ-1_3", "REQ-1_4"]],
    }
    response = await async_client.post(
        f"{url}/upload", files={"file": ("reqs.json", json.dumps(data))}
    )
    assert response.status_code == 200
    assert response.json()["ground_truth_count"] == 1

    reqs = {
        req["custom_id"]: req
        for req in (await async_client.get(f"{url}/requirements")).json()
    }
    assert set(reqs) == {"REQ-1", "REQ-1_2", "REQ-1_3", "REQ-1_4", "REQ-003"}
    assert reqs["REQ-1_3"]["version"] == "2.0.0"
    assert json.loads(reqs["REQ-1_3"]["structured_data"]) == structure


@pytest.mark.asyncio
async def test_empty_batch_keeps_requirements_until_delete_all(
    async_client, project_id
):
    url = f"/projects/{project_id}/requirements"
    created = await async_client.post(url, json={"custom_id": "REQ-1", "text": "Save"})
    assert created.status_code == 200

    empty_batch = await async_client.request("DELETE", f"{url}/batch", json=[])
    assert empty_batch.status_code == 200
    assert len((await async_client.get(url)).json()) == 1

    assert (await async_client.delete(url)).status_code == 200
    assert (await async_client.get(url)).json() == []
