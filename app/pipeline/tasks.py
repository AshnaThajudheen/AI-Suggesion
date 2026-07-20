import asyncio
import re
import structlog
from datetime import datetime, timezone
from sqlalchemy.future import select
from sqlalchemy import update
from tenacity import retry, stop_after_attempt, wait_exponential

from app.db.mysql import AsyncSessionLocal
from app.db.models import SuggestionData, APIKey
from app.db.models import Base  # Just in case we need database definitions
from app.dependencies import get_elasticsearch_service, get_qdrant_service, get_embedding_service
from app.pipeline.cleaner import TextCleaner

logger = structlog.get_logger()

# Helper to split text into sentences
def split_into_sentences(text: str) -> list[str]:
    """Basic sentence splitter using regex."""
    if not text:
        return []
    # Split by periods, question marks, or exclamation marks followed by whitespace
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if len(s.strip()) > 3]

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def sync_words_to_es(words: list[SuggestionData]) -> None:
    es = get_elasticsearch_service()
    documents = [
        {
            "word": word.text,
            "usage_count": word.usage_count
        }
        for word in words
    ]
    await es.bulk_index_documents("words", documents)

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def sync_sentences_to_es_and_qdrant(sentences: list[SuggestionData]) -> None:
    es = get_elasticsearch_service()
    qdrant = get_qdrant_service()
    embedder = get_embedding_service()
    
    texts = [s.text for s in sentences]
    vectors = embedder.get_embeddings_batch(texts)
    
    # 1. Index in Elasticsearch
    es_documents = [
        {
            "id": s.id,
            "text": s.text,
            "usage_count": s.usage_count,
            "created_at": s.created_at.isoformat() if s.created_at else datetime.now(timezone.utc).isoformat()
        }
        for s in sentences
    ]
    await es.bulk_index_documents("sentences", es_documents)
    
    # 2. Index in Qdrant
    qdrant_ids = [s.id for s in sentences]
    qdrant_payloads = [
        {
            "text": s.text,
            "usage_count": s.usage_count,
            "created_at": s.created_at.isoformat() if s.created_at else datetime.now(timezone.utc).isoformat()
        }
        for s in sentences
    ]
    await qdrant.upsert_vectors("sentences", qdrant_ids, vectors, qdrant_payloads)

async def ingest_raw_complaints(session) -> int:
    """
    Reads records from the complaints table (client data), extracts sentences, 
    and inserts/merges them into suggestion_data as PENDING.
    """
    # Since we simulate the complaints table, let's fetch all complaints.
    # To keep track of processed complaints in a real setting, we would filter by a date or id.
    # For this project, we fetch all complaints and upsert them.
    from sqlalchemy import text as sql_text
    
    try:
        result = await session.execute(sql_text("SELECT id, description FROM complaints"))
        complaints = result.all()
    except Exception as e:
        logger.warn("complaints_table_read_failed_skipping_ingestion", exception=str(e))
        return 0

    new_suggestions_count = 0
    for cid, desc in complaints:
        sentences = split_into_sentences(desc)
        for s_text in sentences:
            cleaned = TextCleaner.clean_text(s_text)
            if not cleaned or len(cleaned) < 8:
                continue
                
            # Check if this sentence already exists in suggestion_data
            stmt = select(SuggestionData).where(SuggestionData.text == s_text, SuggestionData.type == "SENTENCE")
            res = await session.execute(stmt)
            existing = res.scalar_one_or_none()
            
            if existing:
                existing.usage_count += 1
                existing.embedding_status = "PENDING"
            else:
                new_item = SuggestionData(
                    text=s_text,
                    type="SENTENCE",
                    source=f"complaint_{cid}",
                    usage_count=1,
                    embedding_status="PENDING"
                )
                session.add(new_item)
            new_suggestions_count += 1
            
    await session.commit()
    logger.info("complaints_ingestion_completed", new_suggestions_added=new_suggestions_count)
    return new_suggestions_count

async def run_learning_pipeline() -> dict:
    """The master pipeline task running nightly or manually triggered."""
    logger.info("learning_pipeline_started")
    start_time = datetime.now()
    
    counts = {
        "processed": 0,
        "failed": 0,
        "skipped": 0
    }
    
    async with AsyncSessionLocal() as session:
        # Step 1: Ingest raw complaints into suggestion_data
        await ingest_raw_complaints(session)
        
        # Step 2: Fetch PENDING suggestions to process
        stmt = select(SuggestionData).where(SuggestionData.embedding_status == "PENDING")
        result = await session.execute(stmt)
        pending_items = result.scalars().all()
        
        if not pending_items:
            logger.info("learning_pipeline_finished_no_pending_records")
            return {
                "status": "success",
                "counts": counts,
                "duration_sec": (datetime.now() - start_time).total_seconds()
            }
            
        words_to_sync = [item for item in pending_items if item.type == "WORD"]
        sentences_to_sync = [item for item in pending_items if item.type == "SENTENCE"]
        
        # Process Words
        if words_to_sync:
            try:
                await sync_words_to_es(words_to_sync)
                for w in words_to_sync:
                    w.embedding_status = "PROCESSED"
                counts["processed"] += len(words_to_sync)
            except Exception as e:
                logger.error("sync_words_failed", exception=str(e))
                for w in words_to_sync:
                    w.embedding_status = "FAILED"
                counts["failed"] += len(words_to_sync)
                
        # Process Sentences
        if sentences_to_sync:
            # We can process in batches of 64
            batch_size = 64
            for i in range(0, len(sentences_to_sync), batch_size):
                batch = sentences_to_sync[i:i + batch_size]
                try:
                    await sync_sentences_to_es_and_qdrant(batch)
                    for s in batch:
                        s.embedding_status = "PROCESSED"
                    counts["processed"] += len(batch)
                except Exception as e:
                    logger.error("sync_sentences_batch_failed", batch_index=i, exception=str(e))
                    for s in batch:
                        s.embedding_status = "FAILED"
                    counts["failed"] += len(batch)
                    
        await session.commit()
        
    duration = (datetime.now() - start_time).total_seconds()
    logger.info("learning_pipeline_completed", counts=counts, duration_sec=duration)
    
    return {
        "status": "success" if counts["failed"] == 0 else "partial_failure",
        "counts": counts,
        "duration_sec": duration
    }
