import time
import structlog
from fastapi import APIRouter, Query, Depends
from app.dependencies import get_elasticsearch_service, get_cache_service
from app.services.elasticsearch_service import ElasticsearchService
from app.services.cache_service import CacheService
from app.models.response import WordSuggestionResponse

logger = structlog.get_logger()
router = APIRouter()

@router.get("/word", response_model=WordSuggestionResponse)
async def get_word_suggestions(
    q: str = Query(..., min_length=1, description="Word prefix query"),
    limit: int = Query(5, ge=1, le=50, description="Max suggestions to return"),
    es_service: ElasticsearchService = Depends(get_elasticsearch_service),
    cache_service: CacheService = Depends(get_cache_service)
):
    start_time = time.perf_counter()
    
    # 1. Check in-memory cache
    cache_key = f"word_{q.lower().strip()}_{limit}"
    cached_suggestions = cache_service.get(cache_key)
    
    if cached_suggestions is not None:
        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.info("word_suggestions_cache_hit", query=q, duration_ms=round(duration_ms, 2))
        return WordSuggestionResponse(
            query=q,
            suggestions=cached_suggestions,
            response_time_ms=round(duration_ms, 2)
        )
        
    # 2. Cache miss -> query Elasticsearch
    suggestions = await es_service.search_suggestions("words", q.lower().strip(), limit)
    
    # 3. Store in cache
    cache_service.set(cache_key, suggestions)
    
    duration_ms = (time.perf_counter() - start_time) * 1000
    logger.info("word_suggestions_cache_miss", query=q, duration_ms=round(duration_ms, 2))
    
    return WordSuggestionResponse(
        query=q,
        suggestions=suggestions,
        response_time_ms=round(duration_ms, 2)
    )
