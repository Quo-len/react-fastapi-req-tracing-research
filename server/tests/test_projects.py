import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_project(async_client: AsyncClient):
    response = await async_client.post(
        "/projects/",
        json={"name": "Test Project", "description": "This is a test project"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Project"
    assert data["description"] == "This is a test project"
    assert "_id" in data
    return data["_id"]

@pytest.mark.asyncio
async def test_get_projects(async_client: AsyncClient):
    # Create one first
    await test_create_project(async_client)
    
    response = await async_client.get("/projects/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["name"] == "Test Project"

@pytest.mark.asyncio
async def test_get_project_by_id(async_client: AsyncClient):
    project_id = await test_create_project(async_client)
    
    response = await async_client.get(f"/projects/{project_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["_id"] == project_id
    assert data["name"] == "Test Project"

@pytest.mark.asyncio
async def test_update_project(async_client: AsyncClient):
    project_id = await test_create_project(async_client)
    
    response = await async_client.put(
        f"/projects/{project_id}",
        json={"name": "Updated Name", "description": "Updated desc"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Name"
    assert data["description"] == "Updated desc"

@pytest.mark.asyncio
async def test_delete_project(async_client: AsyncClient):
    project_id = await test_create_project(async_client)
    
    response = await async_client.delete(f"/projects/{project_id}")
    assert response.status_code == 200
    
    # Verify it is deleted
    response2 = await async_client.get(f"/projects/{project_id}")
    assert response2.status_code == 404

@pytest.mark.asyncio
async def test_load_preset_dataset_and_ground_truth(async_client: AsyncClient):
    create_res = await async_client.post(
        "/projects/",
        json={"name": "Preset Test", "description": "Testing preset loading"}
    )
    assert create_res.status_code == 200
    p_id = create_res.json()["_id"]

    preset_res = await async_client.post(
        f"/projects/{p_id}/load-preset",
        params={"preset_name": "dataset_s"}
    )
    assert preset_res.status_code == 200
    data = preset_res.json()
    assert data["count"] == 20

    gt_res = await async_client.get(f"/projects/{p_id}/ground-truth")
    assert gt_res.status_code == 200
    gt_data = gt_res.json()
    assert gt_data["count"] > 0
    assert gt_data["has_ground_truth"] is True
