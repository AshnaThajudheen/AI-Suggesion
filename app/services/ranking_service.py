import math
from datetime import datetime, timezone
from typing import Dict, List, Any

class RankingService:
    def fuse_results(
        self,
        semantic_results: List[Dict[str, Any]],  # e.g., [{"text": str, "score": float, "usage_count": int, "created_at": str}]
        keyword_results: List[Dict[str, Any]],   # e.g., [{"text": str, "score": float, "usage_count": int, "created_at": str}]
        limit: int
    ) -> List[Dict[str, Any]]:
        """
        Fuses and ranks suggestions from Qdrant (semantic) and Elasticsearch (keyword).
        
        Fusing weights:
        - 40% Semantic (Cosine similarity score normalized to [0,1])
        - 30% Keyword (BM25 score normalized relative to max score in result set)
        - 20% Usage Frequency (Logarithmic scaling of usage_count relative to max in results)
        - 10% Recency (Exponential decay based on hours since created_at, 30 days half-life)
        """
        fused: Dict[str, Dict[str, Any]] = {}
        
        def parse_date(date_val) -> datetime:
            if isinstance(date_val, datetime):
                return date_val.replace(tzinfo=timezone.utc) if date_val.tzinfo is None else date_val
            if not date_val:
                return datetime.now(timezone.utc)
            try:
                # Handle standard isoformat strings
                return datetime.fromisoformat(str(date_val).replace("Z", "+00:00"))
            except Exception:
                return datetime.now(timezone.utc)

        # 1. Process Semantic Results
        for hit in semantic_results:
            text = hit["text"]
            # cosine score is typically [0, 1] for positive matches, clamp just in case
            sem_score = max(0.0, min(1.0, hit["score"]))
            fused[text] = {
                "text": text,
                "semantic_score": sem_score,
                "keyword_score": 0.0,
                "usage_count": hit.get("usage_count", 0),
                "created_at": parse_date(hit.get("created_at")),
            }
            
        # 2. Process Keyword Results
        max_es_score = max([hit["score"] for hit in keyword_results]) if keyword_results else 1.0
        if max_es_score <= 0.0:
            max_es_score = 1.0
            
        for hit in keyword_results:
            text = hit["text"]
            norm_es_score = hit["score"] / max_es_score
            if text in fused:
                fused[text]["keyword_score"] = norm_es_score
                fused[text]["usage_count"] = max(fused[text]["usage_count"], hit.get("usage_count", 0))
            else:
                fused[text] = {
                    "text": text,
                    "semantic_score": 0.0,
                    "keyword_score": norm_es_score,
                    "usage_count": hit.get("usage_count", 0),
                    "created_at": parse_date(hit.get("created_at")),
                }
                
        if not fused:
            return []

        # 3. Calculate Normalized Usage and Recency and Compute Combined Score
        max_usage = max([item["usage_count"] for item in fused.values()])
        if max_usage <= 0:
            max_usage = 1
            
        now = datetime.now(timezone.utc)
        ranked_list = []
        
        for text, item in fused.items():
            # Usage frequency normalized log scale
            usage_score = math.log1p(item["usage_count"]) / math.log1p(max_usage)
            
            # Recency exponential decay (30 days half-life)
            age_seconds = (now - item["created_at"]).total_seconds()
            age_hours = max(0.0, age_seconds / 3600.0)
            recency_score = math.exp(-age_hours / 720.0)
            
            # Score fusion
            final_score = (
                0.40 * item["semantic_score"] +
                0.30 * item["keyword_score"] +
                0.20 * usage_score +
                0.10 * recency_score
            )
            
            ranked_list.append({
                "text": text,
                "score": round(final_score, 4)
            })
            
        # Sort descending
        ranked_list.sort(key=lambda x: x["score"], reverse=True)
        return ranked_list[:limit]
