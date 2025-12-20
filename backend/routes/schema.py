"""
Schema API routes - Get database schema information.
"""
from fastapi import APIRouter
from loguru import logger

from database.db_manager import db_manager

router = APIRouter(prefix="/api", tags=["schema"])


@router.get("/schema")
async def get_schema():
    """
    Get database schema information.

    Returns:
        Database schema with tables, columns, and relationships
    """
    logger.info("GET /api/schema")

    try:
        schema = db_manager.get_schema()
        return schema

    except Exception as e:
        logger.error(f"Failed to get schema: {e}")
        return {
            "success": False,
            "tables": {},
            "table_count": 0,
            "error": str(e)
        }

