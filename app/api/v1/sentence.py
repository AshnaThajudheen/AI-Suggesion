import time
import asyncio
import structlog
from fastapi import APIRouter, Depends
from app.dependencies import (
    get_elasticsearch_service,
    get_cache_service,
    get_embedding_service,
    get_qdrant_service,
    get_ranking_service
)
from app.services.elasticsearch_service import ElasticsearchService
from app.services.cache_service import CacheService
from app.services.embedding_service import EmbeddingService
from app.services.qdrant_service import QdrantService
from app.services.ranking_service import RankingService
from app.models.request import SentenceSuggestionRequest
from app.models.response import SentenceSuggestionResponse, SentenceSuggestionItem

logger = structlog.get_logger()
router = APIRouter()

@router.post("/sentence", response_model=SentenceSuggestionResponse)
async def get_sentence_suggestions(
    payload: SentenceSuggestionRequest,
    es_service: ElasticsearchService = Depends(get_elasticsearch_service),
    cache_service: CacheService = Depends(get_cache_service),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    qdrant_service: QdrantService = Depends(get_qdrant_service),
    ranking_service: RankingService = Depends(get_ranking_service)
):
    start_time = time.perf_counter()
    
    # 1. In-memory cache lookup
    cache_key = f"sentence_{payload.text.lower().strip()}_{payload.limit}"
    cached_results = cache_service.get(cache_key)
    
    if cached_results is not None:
        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.info("sentence_suggestions_cache_hit", query=payload.text, duration_ms=round(duration_ms, 2))
        return SentenceSuggestionResponse(
            query=payload.text,
            suggestions=[SentenceSuggestionItem(**item) for item in cached_results],
            response_time_ms=round(duration_ms, 2)
        )
        
    # 2. Get vector embedding
    query_vector = embedding_service.get_embedding(payload.text)
    
    # 3. Parallel search queries in Elasticsearch & Qdrant
    es_task = es_service.search_sentences("sentences", payload.text, limit=payload.limit * 2)
    qdrant_task = qdrant_service.search_vectors("sentences", query_vector, limit=payload.limit * 2)
    
    es_results, qdrant_results = await asyncio.gather(es_task, qdrant_task)
    
    # 4. Result rank fusion
    fused_results = ranking_service.fuse_results(
        semantic_results=qdrant_results,
        keyword_results=es_results,
        limit=payload.limit
    )
    
    # 5. Cache the results
    cache_service.set(cache_key, fused_results)
    
    duration_ms = (time.perf_counter() - start_time) * 1000
    logger.info("sentence_suggestions_cache_miss", query=payload.text, duration_ms=round(duration_ms, 2))
    
    return SentenceSuggestionResponse(
        query=payload.text,
        suggestions=[SentenceSuggestionItem(**item) for item in fused_results],
        response_time_ms=round(duration_ms, 2)
    )
