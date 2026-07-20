from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.mysql import AsyncSessionLocal
from app.config import settings
from app.services.elasticsearch_service import ElasticsearchService
from app.services.cache_service import CacheService
from app.services.embedding_service import EmbeddingService
from app.services.qdrant_service import QdrantService
from app.services.ranking_service import RankingService

# Singletons initialized once to share connection pools
es_service = ElasticsearchService(hosts=[settings.ELASTICSEARCH_URL])
cache_service = CacheService(ttl=60, maxsize=1000)
embedding_service = EmbeddingService()
qdrant_service = QdrantService(url=settings.QDRANT_URL)
ranking_service = RankingService()

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session

def get_elasticsearch_service() -> ElasticsearchService:
    return es_service

def get_cache_service() -> CacheService:
    return cache_service

def get_embedding_service() -> EmbeddingService:
    return embedding_service

def get_qdrant_service() -> QdrantService:
    return qdrant_service

def get_ranking_service() -> RankingService:
    return ranking_service
