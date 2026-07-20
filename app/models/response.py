from typing import List, Dict
from pydantic import BaseModel, Field

class WordSuggestionResponse(BaseModel):
    query: str = Field(..., description="The original prefix query")
    suggestions: List[str] = Field(..., description="List of word autocomplete suggestions")
    response_time_ms: float = Field(..., description="Query processing duration in milliseconds")

class SentenceSuggestionItem(BaseModel):
    text: str = Field(..., description="The suggested sentence completion")
    score: float = Field(..., description="Similarity or ranking score of the suggestion")

class SentenceSuggestionResponse(BaseModel):
    query: str = Field(..., description="The original partial sentence query")
    suggestions: List[SentenceSuggestionItem] = Field(..., description="List of sentence completion suggestions with scores")
    response_time_ms: float = Field(..., description="Query processing duration in milliseconds")

class HealthCheckResponse(BaseModel):
    status: str = Field(..., description="Overall system health status")
    elasticsearch: str = Field(..., description="Elasticsearch service status")
    qdrant: str = Field(..., description="Qdrant service status")
    mysql: str = Field(..., description="MySQL database status")
