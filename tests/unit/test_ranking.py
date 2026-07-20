from app.services.ranking_service import RankingService
from datetime import datetime, timezone, timedelta

def test_ranking_service_hybrid_fusing():
    ranker = RankingService()
    
    # 2 hours ago
    t1 = datetime.now(timezone.utc) - timedelta(hours=2)
    # 10 days ago
    t2 = datetime.now(timezone.utc) - timedelta(days=10)
    
    semantic_results = [
        {"text": "billing issue", "score": 0.9, "usage_count": 10, "created_at": t1},
        {"text": "technical issue", "score": 0.7, "usage_count": 50, "created_at": t2}
    ]
    
    keyword_results = [
        {"text": "billing issue", "score": 12.5, "usage_count": 10, "created_at": t1},
        {"text": "technical issue", "score": 8.0, "usage_count": 50, "created_at": t2}
    ]
    
    fused = ranker.fuse_results(semantic_results, keyword_results, limit=5)
    
    assert len(fused) == 2
    # "billing issue" has higher semantic score (0.9 vs 0.7), higher keyword score (12.5 vs 8.0), and is much fresher (2 hrs vs 10 days)
    # It should definitely rank #1
    assert fused[0]["text"] == "billing issue"
    assert fused[0]["score"] > fused[1]["score"]
