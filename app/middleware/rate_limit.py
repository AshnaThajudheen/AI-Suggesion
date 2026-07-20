import time
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
class RateLimitMiddleware(BaseHTTPMiddleware):
    requests: dict[str, list[float]] = {}

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        
        # Skip rate limiting for health, docs, and admin paths
        if path in ("/health", "/docs", "/redoc", "/openapi.json") or path.startswith("/api/v1/admin"):
            return await call_next(request)
            
        # Get details injected by AuthMiddleware
        api_key_hash = getattr(request.state, "api_key_hash", None)
        rate_limit = getattr(request.state, "rate_limit", None)
        
        if not api_key_hash or rate_limit is None:
            return await call_next(request)
            
        now = time.time()
        window = 60.0  # 1 minute window
        
        # Filter request timestamps to only include those in the current window
        user_requests = self.requests.get(api_key_hash, [])
        user_requests = [t for t in user_requests if now - t < window]
        
        if len(user_requests) >= rate_limit:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Rate limit exceeded."}
            )
            
        user_requests.append(now)
        self.requests[api_key_hash] = user_requests
        
        return await call_next(request)
