import os
# Configure environment variables before importing app configurations/modules
os.environ["ENV"] = "testing"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

import asyncio
import pytest
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.db.models import Base, APIKey
from app.config import settings
from app.main import app
from app.dependencies import get_db, get_elasticsearch_service, get_qdrant_service

from app.db.mysql import engine as test_engine, AsyncSessionLocal as TestSessionLocal

class MockClient:
    async def ping(self) -> bool:
        return True
    async def close(self) -> None:
        pass
    async def get_collections(self) -> list:
        return []

class MockElasticsearchService:
    def __init__(self):
        self.client = MockClient()
        
    async def init_index(self, index_name: str, settings_and_mappings: dict) -> None:
        pass
        
    async def index_document(self, index_name: str, doc_id: str, document: dict) -> None:
        pass
        
    async def bulk_index_documents(self, index_name: str, documents: list) -> None:
        pass
        
    async def search_suggestions(self, index_name: str, q: str, limit: int) -> list:
        # Mock responses based on queries to match expectations in tests
        q_clean = q.lower().strip()
        if q_clean.startswith("comp"):
            return ["complaint", "company", "complete"][:limit]
        elif q_clean.startswith("bill"):
            return ["billing"][:limit]
        return []

    async def search_sentences(self, index_name: str, q: str, limit: int) -> list:
        q_clean = q.lower().strip()
        if "raise" in q_clean or "complaint" in q_clean:
            return [
                {
                    "text": "I want to raise a complaint",
                    "score": 4.5,
                    "usage_count": 100,
                    "created_at": "2026-07-20T12:00:00Z"
                },
                {
                    "text": "I want to raise a request",
                    "score": 3.8,
                    "usage_count": 80,
                    "created_at": "2026-07-20T12:00:00Z"
                }
            ][:limit]
        return []
        
    async def close(self) -> None:
        pass

class MockQdrantService:
    def __init__(self):
        self.client = MockClient()

    async def init_collection(self, collection_name: str, vector_size: int = 384) -> None:
        pass

    async def upsert_vectors(self, collection_name: str, ids: list, vectors: list, payloads: list) -> None:
        pass

    async def search_vectors(self, collection_name: str, query_vector: list, limit: int) -> list:
        return [
            {
                "text": "I want to raise a complaint",
                "score": 0.94,
                "usage_count": 100,
                "created_at": "2026-07-20T12:00:00Z"
            },
            {
                "text": "I want to raise a request",
                "score": 0.87,
                "usage_count": 80,
                "created_at": "2026-07-20T12:00:00Z"
            }
        ][:limit]

    async def close(self) -> None:
        pass

@pytest.fixture(scope="session")
def event_loop():
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()

@pytest.fixture(scope="session", autouse=True)
async def init_test_db() -> AsyncGenerator[None, None]:
    async with test_engine.begin() as conn:
        # Recreate tables to ensure a clean slate
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
        
    # Seed a default API key for unit tests
    # API key: test_api_key_123
    # SHA-256 Hash: 3738a9db044b02c2849ff7eb06aa66659462b920e2368335229f25b144343fcf
    async with TestSessionLocal() as session:
        test_key = APIKey(
            app_name="Test Client",
            api_key="3738a9db044b02c2849ff7eb06aa66659462b920e2368335229f25b144343fcf",
            is_active=True,
            rate_limit=5  # Low limit to make testing rate limits easy
        )
        session.add(test_key)
        await session.commit()
        
    yield
    
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()

@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        yield session

# Override get_db and get_elasticsearch_service dependencies in the application
@pytest.fixture(autouse=True)
def override_dependencies() -> None:
    async def _get_test_db():
        async with TestSessionLocal() as session:
            yield session
            
    mock_es = MockElasticsearchService()
    mock_qdrant = MockQdrantService()
    
    app.dependency_overrides[get_db] = _get_test_db
    app.dependency_overrides[get_elasticsearch_service] = lambda: mock_es
    app.dependency_overrides[get_qdrant_service] = lambda: mock_qdrant
    
    yield
    
    app.dependency_overrides.clear()

@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
        yield ac

@pytest.fixture(autouse=True)
def clear_rate_limiter():
    from app.middleware.rate_limit import RateLimitMiddleware
    RateLimitMiddleware.requests.clear()
    yield
    RateLimitMiddleware.requests.clear()
