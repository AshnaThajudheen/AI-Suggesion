import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_rate_limiting_triggered(client: AsyncClient):
    headers = {"X-API-Key": "test_api_key_123"}
    
    # We seeded a rate limit of 5 requests per minute for this key.
    # Send 5 requests.
    for i in range(5):
        response = await client.get("/api/v1/suggestions/word?q=comp", headers=headers)
        assert response.status_code == 200
        
    # The 6th request should exceed the rate limit and return 429.
    response = await client.get("/api/v1/suggestions/word?q=comp", headers=headers)
    assert response.status_code == 429
    assert response.json()["detail"] == "Too many requests. Rate limit exceeded."
