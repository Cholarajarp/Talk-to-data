"""
Cache Manager for query result caching.
Uses in-memory caching with TTL support.
"""
from typing import Any, Optional
from datetime import datetime, timedelta
from collections import OrderedDict
import hashlib
import json
from loguru import logger


class CacheManager:
    """Simple in-memory cache with TTL support."""

    def __init__(self, max_size: int = 100, default_ttl: int = 300):
        """
        Initialize cache manager.

        Args:
            max_size: Maximum number of cached items
            default_ttl: Default time-to-live in seconds
        """
        self.cache = OrderedDict()
        self.max_size = max_size
        self.default_ttl = default_ttl
        logger.info(f"Cache initialized: max_size={max_size}, ttl={default_ttl}s")

    def _generate_key(self, query: str, params: Optional[dict] = None) -> str:
        """Generate cache key from query and parameters."""
        cache_data = {
            "query": query.strip().lower(),
            "params": params or {}
        }
        cache_string = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_string.encode()).hexdigest()

    def get(self, query: str, params: Optional[dict] = None) -> Optional[Any]:
        """
        Get cached result for a query.

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            Cached result or None if not found/expired
        """
        key = self._generate_key(query, params)

        if key not in self.cache:
            return None

        cached_item = self.cache[key]

        # Check if expired
        if datetime.now() > cached_item["expires_at"]:
            del self.cache[key]
            logger.debug(f"Cache expired for key: {key[:8]}...")
            return None

        # Move to end (most recently used)
        self.cache.move_to_end(key)

        logger.debug(f"Cache hit for key: {key[:8]}...")
        return cached_item["data"]

    def set(
        self,
        query: str,
        data: Any,
        params: Optional[dict] = None,
        ttl: Optional[int] = None
    ):
        """
        Cache a query result.

        Args:
            query: SQL query string
            data: Data to cache
            params: Query parameters
            ttl: Time-to-live in seconds (uses default if None)
        """
        key = self._generate_key(query, params)
        ttl = ttl or self.default_ttl

        # Enforce max size (LRU eviction)
        if len(self.cache) >= self.max_size:
            # Remove oldest item
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
            logger.debug(f"Cache full, evicted key: {oldest_key[:8]}...")

        # Add to cache
        self.cache[key] = {
            "data": data,
            "cached_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(seconds=ttl)
        }

        logger.debug(f"Cached result for key: {key[:8]}... (ttl={ttl}s)")

    def clear(self):
        """Clear all cached items."""
        self.cache.clear()
        logger.info("Cache cleared")

    def get_stats(self) -> dict:
        """Get cache statistics."""
        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "default_ttl": self.default_ttl
        }


# Global cache manager instance
cache_manager = CacheManager()

