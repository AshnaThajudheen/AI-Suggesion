import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_auth_missing_api_key(client: AsyncClient):
    response = await client.get("/api/v1/suggestions/word?q=comp")
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing X-API-Key header"

@pytest.mark.asyncio
async def test_auth_invalid_api_key(client: AsyncClient):
    response = await client.get(
        "/api/v1/suggestions/word?q=comp",
        headers={"X-API-Key": "wrong_key"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or inactive API key"

@pytest.mark.asyncio
async def test_auth_valid_api_key(client: AsyncClient):
    response = await client.get(
        "/api/v1/suggestions/word?q=comp",
        headers={"X-API-Key": "test_api_key_123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "comp"
    assert "suggestions" in data
    assert "response_time_ms" in data

@pytest.mark.asyncio
async def test_auth_health_check_bypassed(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_admin_auth_missing_key(client: AsyncClient):
    response = await client.post("/api/v1/admin/pipeline/trigger")
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing X-Admin-Key"

@pytest.mark.asyncio
async def test_admin_auth_invalid_key(client: AsyncClient):
    response = await client.post(
        "/api/v1/admin/pipeline/trigger",
        headers={"X-Admin-Key": "wrong_admin_key"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing X-Admin-Key"

@pytest.mark.asyncio
async def test_admin_auth_valid_key(client: AsyncClient):
    response = await client.post(
        "/api/v1/admin/pipeline/trigger",
        headers={"X-Admin-Key": "admin_super_secret_key_123"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
