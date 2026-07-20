from cachetools import TTLCache
from typing import Any, Optional

class CacheService:
    def __init__(self, ttl: int = 60, maxsize: int = 1000):
        self.cache = TTLCache(maxsize=maxsize, ttl=ttl)

    def get(self, key: str) -> Optional[Any]:
        """Retrieve value from cache."""
        return self.cache.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value in cache."""
        self.cache[key] = value

    def clear(self) -> None:
        """Clear all entries."""
        self.cache.clear()
