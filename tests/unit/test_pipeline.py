from app.pipeline.cleaner import TextCleaner
from app.pipeline.tasks import run_learning_pipeline, split_into_sentences
import pytest

def test_text_cleaner_normalize():
    raw_text = "  Hello, World!!! This is a Test... 123  "
    cleaned = TextCleaner.clean_text(raw_text)
    assert cleaned == "hello world this is a test 123"

def test_text_cleaner_remove_stopwords():
    raw_text = "I want to raise a complaint about my billing"
    filtered = TextCleaner.remove_stopwords(raw_text)
    # Stopwords like 'i', 'want', 'to', 'a', 'about', 'my' should be removed
    assert "complaint" in filtered
    assert "billing" in filtered
    assert "want" not in filtered
    assert "about" not in filtered

def test_split_into_sentences():
    text = "Hello! I want to raise a complaint. Please help? Thank you."
    sentences = split_into_sentences(text)
    assert len(sentences) == 4
    assert sentences[0] == "Hello!"
    assert sentences[1] == "I want to raise a complaint."
    assert sentences[2] == "Please help?"
    assert sentences[3] == "Thank you."

@pytest.mark.asyncio
async def test_run_learning_pipeline():
    result = await run_learning_pipeline()
    assert result["status"] in ("success", "partial_failure")
    assert "counts" in result
    assert "duration_sec" in result
