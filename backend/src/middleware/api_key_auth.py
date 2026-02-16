"""
API key authentication middleware for ChatGPT App integration.
Validates Bearer token in Authorization header against CHATGPT_API_KEY.
"""
import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

# Paths that skip API key authentication
SKIP_AUTH_PATHS = {
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/openapi-chatgpt.json",
}


class ApiKeyAuthMiddleware(BaseHTTPMiddleware):
    """Middleware that validates API key from Authorization: Bearer header."""

    def __init__(self, app, api_key: str):
        super().__init__(app)
        self.api_key = api_key

    async def dispatch(self, request: Request, call_next):
        # Skip auth if no API key is configured
        if not self.api_key:
            return await call_next(request)

        # Skip auth for exempt paths
        if request.url.path in SKIP_AUTH_PATHS:
            return await call_next(request)

        # Skip auth for OPTIONS (CORS preflight)
        if request.method == "OPTIONS":
            return await call_next(request)

        # Extract and validate Bearer token
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={
                    "error": "UNAUTHORIZED",
                    "message": "Missing or invalid Authorization header. Expected: Bearer <API key>",
                },
            )

        token = auth_header[7:]  # Strip "Bearer " prefix
        if token != self.api_key:
            logger.warning("Invalid API key attempt from %s", request.client.host if request.client else "unknown")
            return JSONResponse(
                status_code=401,
                content={
                    "error": "UNAUTHORIZED",
                    "message": "Invalid API key.",
                },
            )

        return await call_next(request)
