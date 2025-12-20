"""
Authentication and rate limiting middleware for production deployments.
"""
from fastapi import Request, HTTPException, status
from fastapi.security import APIKeyHeader
from typing import Optional
import time
from collections import defaultdict, deque
from loguru import logger

from backend.config import settings


# API Key authentication
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class RateLimiter:
    """Simple in-memory rate limiter."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(deque)

    def is_allowed(self, client_id: str) -> bool:
        """Check if request is allowed based on rate limit."""
        now = time.time()
        window_start = now - self.window_seconds

        # Clean old requests
        client_requests = self.requests[client_id]
        while client_requests and client_requests[0] < window_start:
            client_requests.popleft()

        # Check limit
        if len(client_requests) >= self.max_requests:
            return False

        # Add current request
        client_requests.append(now)
        return True

    def get_remaining(self, client_id: str) -> int:
        """Get remaining requests for client."""
        now = time.time()
        window_start = now - self.window_seconds

        client_requests = self.requests[client_id]
        # Count requests in current window
        valid_requests = sum(1 for req_time in client_requests if req_time >= window_start)
        return max(0, self.max_requests - valid_requests)


# Global rate limiter instance
rate_limiter = RateLimiter(
    max_requests=getattr(settings, 'rate_limit_per_minute', 60),
    window_seconds=60
)


async def verify_api_key(api_key: Optional[str] = None) -> bool:
    """Verify API key if authentication is enabled."""
    # Skip auth if disabled
    if not getattr(settings, 'enable_auth', False):
        return True

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is missing. Include X-API-Key header."
        )

    expected_key = getattr(settings, 'api_key', '')
    if not expected_key:
        logger.warning("AUTH enabled but no API_KEY configured!")
        return True

    if api_key != expected_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    return True


async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware."""
    # Get client identifier
    client_ip = request.client.host if request.client else "unknown"

    # Check rate limit
    if not rate_limiter.is_allowed(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Maximum {rate_limiter.max_requests} requests per minute.",
            headers={"Retry-After": "60"}
        )

    # Add rate limit headers
    response = await call_next(request)
    remaining = rate_limiter.get_remaining(client_ip)
    response.headers["X-RateLimit-Limit"] = str(rate_limiter.max_requests)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(int(time.time() + 60))

    return response
