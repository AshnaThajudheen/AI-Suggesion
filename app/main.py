from contextlib import asynccontextmanager
import structlog
from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import text
from sqlalchemy.future import select
from prometheus_fastapi_instrumentator import Instrumentator

from app.config import settings
from app.api.v1.router import api_router
from app.dependencies import get_db, get_elasticsearch_service, get_qdrant_service, get_embedding_service
from app.models.response import HealthCheckResponse
from app.middleware.logging import LoggingMiddleware
from app.middleware.auth import AuthMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.db.mysql import AsyncSessionLocal, engine
from app.db.models import Base, APIKey, SuggestionData
from app.services.elasticsearch_service import ElasticsearchService, WORDS_INDEX_SETTINGS, SENTENCES_INDEX_SETTINGS
from app.services.qdrant_service import QdrantService
from app.pipeline.scheduler import start_scheduler, stop_scheduler

logger = structlog.get_logger()

# Startup operations setup
async def startup_db_setup():
    logger.info("startup_db_setup_tables_check")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    async with AsyncSessionLocal() as session:
        # Seed API key
        result = await session.execute(select(APIKey))
        if not result.scalars().first():
            logger.info("startup_db_seeding_api_key")
            test_key = APIKey(
                app_name="Test Client Application",
                api_key="3738a9db044b02c2849ff7eb06aa66659462b920e2368335229f25b144343fcf",
                is_active=True,
                rate_limit=100
            )
            session.add(test_key)

        # Seed suggestion_data
        result = await session.execute(select(SuggestionData))
        if not result.scalars().first():
            logger.info("startup_db_seeding_suggestions")
            default_suggestions = [
                # Words
                SuggestionData(text="complaint", type="WORD", usage_count=50),
                SuggestionData(text="company", type="WORD", usage_count=30),
                SuggestionData(text="complete", type="WORD", usage_count=20),
                SuggestionData(text="customer", type="WORD", usage_count=45),
                SuggestionData(text="billing", type="WORD", usage_count=40),
                SuggestionData(text="support", type="WORD", usage_count=35),
                SuggestionData(text="refund", type="WORD", usage_count=25),
                SuggestionData(text="technical", type="WORD", usage_count=15),
                SuggestionData(text="manager", type="WORD", usage_count=12),
                SuggestionData(text="employee", type="WORD", usage_count=10),
                SuggestionData(text="attendance", type="WORD", usage_count=8),
                SuggestionData(text="leave", type="WORD", usage_count=5),
                
                # Sentences
                SuggestionData(text="I want to raise a complaint", type="SENTENCE", usage_count=100),
                SuggestionData(text="I want to raise a request", type="SENTENCE", usage_count=80),
                SuggestionData(text="How do I request a refund?", type="SENTENCE", usage_count=60),
                SuggestionData(text="My billing information is incorrect", type="SENTENCE", usage_count=40),
                SuggestionData(text="Can I speak with technical support?", type="SENTENCE", usage_count=50)
            ]
            session.add_all(default_suggestions)
        await session.commit()

async def sync_mysql_to_elasticsearch():
    es = get_elasticsearch_service()
    
    # 1. Initialize words index mapping and analyzers
    await es.init_index("words", WORDS_INDEX_SETTINGS)
    
    # 2. Fetch words from MySQL
    async with AsyncSessionLocal() as session:
        stmt = select(SuggestionData).where(SuggestionData.type == "WORD")
        result = await session.execute(stmt)
        words = result.scalars().all()
        
    if not words:
        logger.info("no_words_to_sync")
        return
        
    # 3. Format documents
    documents = [
        {
            "word": word.text,
            "usage_count": word.usage_count
        }
        for word in words
    ]
    
    # 4. Bulk index
    await es.bulk_index_documents("words", documents)
    logger.info("mysql_to_elasticsearch_word_sync_completed", count=len(documents))

async def sync_mysql_to_qdrant_and_es_sentences():
    es = get_elasticsearch_service()
    qdrant = get_qdrant_service()
    embedder = get_embedding_service()
    
    # 1. Initialize indices
    await qdrant.init_collection("sentences")
    await es.init_index("sentences", SENTENCES_INDEX_SETTINGS)
    
    # 2. Fetch sentences from MySQL
    async with AsyncSessionLocal() as session:
        stmt = select(SuggestionData).where(SuggestionData.type == "SENTENCE")
        result = await session.execute(stmt)
        sentences = result.scalars().all()
        
    if not sentences:
        logger.info("no_sentences_to_sync")
        return
        
    # 3. Generate embeddings
    texts = [s.text for s in sentences]
    vectors = embedder.get_embeddings_batch(texts)
    
    # 4. Sync Qdrant
    q_ids = [s.id for s in sentences]
    q_payloads = [
        {
            "text": s.text,
            "usage_count": s.usage_count,
            "created_at": s.created_at.isoformat() if s.created_at else datetime.now().isoformat()
        }
        for s in sentences
    ]
    await qdrant.upsert_vectors("sentences", q_ids, vectors, q_payloads)
    
    # 5. Sync ES
    es_documents = [
        {
            "id": s.id,
            "text": s.text,
            "usage_count": s.usage_count,
            "created_at": s.created_at.isoformat() if s.created_at else datetime.now().isoformat()
        }
        for s in sentences
    ]
    await es.bulk_index_documents("sentences", es_documents)
    logger.info("mysql_to_qdrant_and_es_sentence_sync_completed", count=len(sentences))

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info("application_startup")
    try:
        await startup_db_setup()
        await sync_mysql_to_elasticsearch()
        await sync_mysql_to_qdrant_and_es_sentences()
        
        # Start background job scheduler
        start_scheduler()
    except Exception as e:
        logger.error("startup_initialization_failed", exception=str(e))
        
    yield
    
    # Shutdown actions
    logger.info("application_shutdown")
    stop_scheduler()
    
    es = get_elasticsearch_service()
    await es.close()
    
    qdrant = get_qdrant_service()
    await qdrant.close()

app = FastAPI(
    title=settings.APP_NAME,
    description="Generic AI Word & Sentence Suggestion Engine API Gateway",
    version="1.0.0",
    lifespan=lifespan
)

# Instrument Prometheus metrics and expose /metrics endpoint
Instrumentator().instrument(app).expose(app)

# Add middlewares in reverse order of execution (stack structure)
# Execution flow: Request -> LoggingMiddleware -> AuthMiddleware -> RateLimitMiddleware -> Endpoint
app.add_middleware(RateLimitMiddleware)
app.add_middleware(AuthMiddleware)
app.add_middleware(LoggingMiddleware)

# Include v1 router
app.include_router(api_router, prefix="/api/v1")

@app.get("/health", response_model=HealthCheckResponse, tags=["System"])
async def health_check(
    db: AsyncSession = Depends(get_db),
    es: ElasticsearchService = Depends(get_elasticsearch_service),
    qdrant: QdrantService = Depends(get_qdrant_service)
):
    mysql_status = "ok"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as e:
        mysql_status = f"error: {str(e)}"
        
    es_status = "ok"
    try:
        await es.client.ping()
    except Exception as e:
        es_status = f"error: {str(e)}"
        
    qdrant_status = "ok"
    try:
        await qdrant.client.get_collections()
    except Exception as e:
        qdrant_status = f"error: {str(e)}"
        
    overall_status = "ok" if (mysql_status == "ok" and es_status == "ok" and qdrant_status == "ok") else "error"
    
    return HealthCheckResponse(
        status=overall_status,
        elasticsearch=es_status,
        qdrant=qdrant_status,
        mysql=mysql_status
    )

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

@app.get("/")
async def get_index():
    return FileResponse("static/index.html")

app.mount("/", StaticFiles(directory="static"), name="static")
