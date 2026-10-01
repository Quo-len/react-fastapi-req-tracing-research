import pytest
from httpx import AsyncClient
from sqlalchemy.future import select
from models.models import User

@pytest.mark.asyncio
async def test_register_user(async_client: AsyncClient, test_db):
    response = await async_client.post(
        "/auth/register",
        json={"username": "newuser", "password": "newpassword"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "newuser"
    assert "_id" in data
    
    # Verify in DB
    result = await test_db.execute(select(User).where(User.username == "newuser"))
    user = result.scalars().first()
    assert user is not None

@pytest.mark.asyncio
async def test_login_user(async_client: AsyncClient, test_user):
    response = await async_client.post(
        "/auth/login",
        data={"username": test_user.username, "password": "testpassword"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


