from pydantic import BaseModel, Field

class SentenceSuggestionRequest(BaseModel):
    text: str = Field(..., max_length=500, description="Partial input text to get sentence suggestions for")
    limit: int = Field(default=5, ge=1, le=50, description="Maximum number of suggestions to return")
