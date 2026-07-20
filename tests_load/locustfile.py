from locust import HttpUser, task, between

class SuggestionEngineUser(HttpUser):
    wait_time = between(0.1, 0.5)  # Rapid requests to simulate high concurrency
    
    @task(3)
    def test_word_suggestions(self):
        """Simulate word autocomplete requests."""
        self.client.get(
            "/api/v1/suggestions/word?q=comp&limit=5",
            headers={"X-API-Key": "test_api_key_123"}
        )
        
    @task(1)
    def test_sentence_suggestions(self):
        """Simulate sentence semantic recommendations."""
        self.client.post(
            "/api/v1/suggestions/sentence",
            headers={"X-API-Key": "test_api_key_123"},
            json={"text": "I want to raise", "limit": 5}
        )
