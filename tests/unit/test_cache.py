from app.services.cache_service import CacheService
import time

def test_cache_service_set_get():
    cache = CacheService(ttl=5, maxsize=10)
    cache.set("test_key", "test_value")
    assert cache.get("test_key") == "test_value"
    assert cache.get("non_existent_key") is None

def test_cache_service_ttl():
    # Cache with 1 second TTL
    cache = CacheService(ttl=1, maxsize=10)
    cache.set("expire_key", "value")
    assert cache.get("expire_key") == "value"
    
    # Wait for expiration
    time.sleep(1.1)
    assert cache.get("expire_key") is None

def test_cache_service_maxsize():
    cache = CacheService(ttl=10, maxsize=2)
    cache.set("k1", "v1")
    cache.set("k2", "v2")
    cache.set("k3", "v3")  # This should evict the first item (k1)
    
    assert cache.get("k3") == "v3"
    assert cache.get("k2") == "v2"
    assert cache.get("k1") is None
