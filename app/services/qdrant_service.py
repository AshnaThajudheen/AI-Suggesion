import structlog
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as qmodels

logger = structlog.get_logger()

class QdrantService:
    def __init__(self, url: str):
        self.url = url
        self.client = AsyncQdrantClient(url=url)

    async def close(self) -> None:
        """Close connection."""
        await self.client.close()

    async def init_collection(self, collection_name: str, vector_size: int = 384) -> None:
        """Initialize collection if it doesn't exist."""
        try:
            exists = await self.client.collection_exists(collection_name)
            if not exists:
                logger.info("creating_qdrant_collection", name=collection_name)
                await self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=qmodels.VectorParams(
                        size=vector_size,
                        distance=qmodels.Distance.COSINE
                    )
                )
            else:
                logger.info("qdrant_collection_exists", name=collection_name)
        except Exception as e:
            logger.error("qdrant_init_collection_failed", collection=collection_name, exception=str(e))

    async def upsert_vectors(
        self,
        collection_name: str,
        ids: list[int],
        vectors: list[list[float]],
        payloads: list[dict]
    ) -> None:
        """Bulk upload vectors to Qdrant."""
        if not ids:
            return
            
        points = [
            qmodels.PointStruct(
                id=pid,
                vector=vec,
                payload=payload
            )
            for pid, vec, payload in zip(ids, vectors, payloads)
        ]
        
        await self.client.upsert(
            collection_name=collection_name,
            points=points
        )
        logger.info("qdrant_upsert_completed", count=len(points), collection=collection_name)

    async def search_vectors(self, collection_name: str, query_vector: list[float], limit: int) -> list[dict]:
        """Search similar vectors in Qdrant and return matches with scores and payloads."""
        try:
            results = await self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit
            )
            return [
                {
                    "text": hit.payload.get("text"),
                    "score": hit.score,
                    "usage_count": hit.payload.get("usage_count", 0),
                    "created_at": hit.payload.get("created_at")
                }
                for hit in results
            ]
        except Exception as e:
            logger.error("qdrant_search_failed", exception=str(e))
            return []
