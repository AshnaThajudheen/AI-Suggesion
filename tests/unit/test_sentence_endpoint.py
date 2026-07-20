import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_sentence_suggestions_unauthorized(client: AsyncClient):
    # No API key header -> should return 401
    response = await client.post(
        "/api/v1/suggestions/sentence",
        json={"text": "I want to raise a complaint", "limit": 5}
    )
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_sentence_suggestions_success(client: AsyncClient):
    headers = {"X-API-Key": "test_api_key_123"}
    payload = {"text": "I want to raise a complaint", "limit": 2}
    
    response = await client.post(
        "/api/v1/suggestions/sentence",
        headers=headers,
        json=payload
    )
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "I want to raise a complaint"
    assert "response_time_ms" in data
    
    suggestions = data["suggestions"]
    assert len(suggestions) <= 2
    for item in suggestions:
        assert "text" in item
        assert "score" in item
        assert isinstance(item["score"], float)

@pytest.mark.asyncio
async def test_sentence_suggestions_caching(client: AsyncClient):
    headers = {"X-API-Key": "test_api_key_123"}
    payload = {"text": "I want to raise", "limit": 2}
    
    # 1. Miss
    res1 = await client.post("/api/v1/suggestions/sentence", headers=headers, json=payload)
    assert res1.status_code == 200
    data1 = res1.json()
    
    # 2. Hit
    res2 = await client.post("/api/v1/suggestions/sentence", headers=headers, json=payload)
    assert res2.status_code == 200
    data2 = res2.json()
    
    assert data2["suggestions"] == data1["suggestions"]
