import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_project(authenticated_client: AsyncClient):
    response = await authenticated_client.post(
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
async def test_get_projects(authenticated_client: AsyncClient):
    # Create one first
    await test_create_project(authenticated_client)
    
    response = await authenticated_client.get("/projects/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["name"] == "Test Project"

@pytest.mark.asyncio
async def test_get_project_by_id(authenticated_client: AsyncClient):
    project_id = await test_create_project(authenticated_client)
    
    response = await authenticated_client.get(f"/projects/{project_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["_id"] == project_id
    assert data["name"] == "Test Project"

@pytest.mark.asyncio
async def test_update_project(authenticated_client: AsyncClient):
    project_id = await test_create_project(authenticated_client)
    
    response = await authenticated_client.put(
        f"/projects/{project_id}",
        json={"name": "Updated Name", "description": "Updated desc"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Name"
    assert data["description"] == "Updated desc"

@pytest.mark.asyncio
async def test_delete_project(authenticated_client: AsyncClient):
    project_id = await test_create_project(authenticated_client)
    
    response = await authenticated_client.delete(f"/projects/{project_id}")
    assert response.status_code == 200
    
    # Verify it is deleted
    response2 = await authenticated_client.get(f"/projects/{project_id}")
    assert response2.status_code == 404
