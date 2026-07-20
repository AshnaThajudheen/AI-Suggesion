import hashlib
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from sqlalchemy.future import select

from app.config import settings
from app.db.mysql import AsyncSessionLocal
from app.db.models import APIKey

class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        
        # Bypass auth for health and documentation endpoints
        if path in ("/health", "/docs", "/redoc", "/openapi.json"):
            return await call_next(request)
            
        # Admin endpoints authentication
        if path.startswith("/api/v1/admin"):
            admin_key = request.headers.get("X-Admin-Key")
            if not admin_key or admin_key != settings.ADMIN_API_KEY:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid or missing X-Admin-Key"}
                )
            return await call_next(request)
            
        # Tenant/API Key endpoints authentication
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing X-API-Key header"}
            )
            
        hashed_key = hashlib.sha256(api_key.encode()).hexdigest()
        
        async with AsyncSessionLocal() as session:
            stmt = select(APIKey).where(APIKey.api_key == hashed_key, APIKey.is_active == True)
            result = await session.execute(stmt)
            db_key = result.scalar_one_or_none()
            
        if not db_key:
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid or inactive API key"}
            )
            
        # Inject tenant details into request state for rate limiting/logging
        request.state.api_key_hash = hashed_key
        request.state.rate_limit = db_key.rate_limit
        request.state.app_name = db_key.app_name
        
        return await call_next(request)
