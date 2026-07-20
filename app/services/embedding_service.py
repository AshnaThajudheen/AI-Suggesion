import hashlib
import structlog
from app.config import settings

logger = structlog.get_logger()

class EmbeddingService:
    def __init__(self):
        self.model = None
        if settings.ENV != "testing":
            logger.info("loading_embedding_model", model_name=settings.EMBEDDING_MODEL_NAME)
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
            except Exception as e:
                logger.error("failed_to_load_embedding_model", exception=str(e))

    def get_embedding(self, text: str) -> list[float]:
        """Convert a single text suggestion into a 384-dimensional vector."""
        if settings.ENV == "testing" or not self.model:
            # Generate a deterministic mock vector based on string hash for testing
            h = hashlib.sha256(text.encode()).digest()
            vector = []
            for i in range(384):
                val = (h[i % len(h)] / 255.0) * 2.0 - 1.0
                vector.append(val)
            return vector
        
        return self.model.encode(text).tolist()

    def get_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        """Convert a batch of texts into vectors in bulk."""
        if settings.ENV == "testing" or not self.model:
            return [self.get_embedding(t) for t in texts]
        
        return self.model.encode(texts).tolist()
