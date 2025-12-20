"""
Advanced logging configuration with file rotation and monitoring.
"""
import sys
import os
from loguru import logger
from pathlib import Path

from backend.config import settings


def setup_logging():
    """Configure logging with file rotation and monitoring."""
    # Remove default logger
    logger.remove()

    # Console logging
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.log_level,
        colorize=True
    )

    # File logging (if enabled)
    if settings.enable_file_logging:
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)

        # Application logs with rotation
        logger.add(
            "logs/app_{time:YYYY-MM-DD}.log",
            rotation="00:00",  # New file at midnight
            retention="30 days",  # Keep logs for 30 days
            compression="zip",  # Compress old logs
            level=settings.log_level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            backtrace=True,
            diagnose=True
        )

        # Error logs separate file
        logger.add(
            "logs/error_{time:YYYY-MM-DD}.log",
            rotation="00:00",
            retention="60 days",
            compression="zip",
            level="ERROR",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}\n{extra}",
            backtrace=True,
            diagnose=True
        )

        # API access logs
        logger.add(
            "logs/access_{time:YYYY-MM-DD}.log",
            rotation="00:00",
            retention="30 days",
            compression="zip",
            level="INFO",
            format="{time:YYYY-MM-DD HH:mm:ss} | {message}",
            filter=lambda record: "API" in record["message"]
        )

    logger.info("Logging configured successfully")


class PerformanceMonitor:
    """Monitor application performance metrics."""

    def __init__(self):
        self.metrics = {
            "total_queries": 0,
            "successful_queries": 0,
            "failed_queries": 0,
            "avg_response_time": 0.0,
            "cache_hits": 0,
            "cache_misses": 0
        }

    def record_query(self, success: bool, response_time: float, cache_hit: bool = False):
        """Record query metrics."""
        self.metrics["total_queries"] += 1

        if success:
            self.metrics["successful_queries"] += 1
        else:
            self.metrics["failed_queries"] += 1

        # Update average response time
        total = self.metrics["total_queries"]
        current_avg = self.metrics["avg_response_time"]
        self.metrics["avg_response_time"] = (
            (current_avg * (total - 1) + response_time) / total
        )

        if cache_hit:
            self.metrics["cache_hits"] += 1
        else:
            self.metrics["cache_misses"] += 1

    def get_metrics(self):
        """Get current metrics."""
        cache_total = self.metrics["cache_hits"] + self.metrics["cache_misses"]
        cache_hit_rate = (
            self.metrics["cache_hits"] / cache_total * 100
            if cache_total > 0 else 0
        )

        return {
            **self.metrics,
            "cache_hit_rate": f"{cache_hit_rate:.2f}%",
            "success_rate": f"{(self.metrics['successful_queries'] / max(self.metrics['total_queries'], 1) * 100):.2f}%"
        }

    def reset_metrics(self):
        """Reset all metrics."""
        for key in self.metrics:
            if isinstance(self.metrics[key], int):
                self.metrics[key] = 0
            else:
                self.metrics[key] = 0.0


# Global performance monitor
performance_monitor = PerformanceMonitor()
