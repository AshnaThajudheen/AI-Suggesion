import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_word_endpoint_caching(client: AsyncClient):
    headers = {"X-API-Key": "test_api_key_123"}
    
    # First request (Cache miss)
    response1 = await client.get("/api/v1/suggestions/word?q=comp", headers=headers)
    assert response1.status_code == 200
    data1 = response1.json()
    assert "complaint" in data1["suggestions"]
    
    # Second request (Cache hit)
    response2 = await client.get("/api/v1/suggestions/word?q=comp", headers=headers)
    assert response2.status_code == 200
    data2 = response2.json()
    
    # Both responses should return identical suggestions
    assert data2["suggestions"] == data1["suggestions"]
