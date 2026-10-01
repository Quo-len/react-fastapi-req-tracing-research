import pytest
from httpx import AsyncClient

@pytest.fixture
async def project_id(authenticated_client: AsyncClient):
    response = await authenticated_client.post(
        "/projects/",
        json={"name": "Req Project", "description": "Proj for reqs"}
    )
    return response.json()["_id"]

@pytest.mark.asyncio
async def test_add_requirement_manual(authenticated_client: AsyncClient, project_id: str):
    response = await authenticated_client.post(
        f"/projects/{project_id}/requirements",
        json={
            "custom_id": "REQ-001",
            "text": "The system shall test requirements.",
            "file_name": "manual",
            "category": "Functional",
            "priority": "High"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["custom_id"] == "REQ-001"
    assert data["text"] == "The system shall test requirements."

@pytest.mark.asyncio
async def test_upload_requirements_file(authenticated_client: AsyncClient, project_id: str):
    file_content = b"REQ-1: The user shall be able to login.\nREQ-2: The system shall be fast."
    files = {"file": ("reqs.txt", file_content, "text/plain")}
    
    response = await authenticated_client.post(
        f"/projects/{project_id}/upload",
        files=files
    )
    assert response.status_code == 200
    assert "Successfully uploaded 2 requirements" in response.json()["message"]
    
    # Verify they were added
    response2 = await authenticated_client.get(f"/projects/{project_id}/requirements")
    assert response2.status_code == 200
    reqs = response2.json()
    assert len(reqs) == 2
    assert reqs[0]["custom_id"] == "REQ-1"
    assert reqs[1]["custom_id"] == "REQ-2"
