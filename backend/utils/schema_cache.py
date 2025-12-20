"""
Advanced Schema Caching and Validation Module.

This module provides:
- Intelligent schema caching with TTL
- Schema validation and type checking
- Auto-suggestions for column names
- Query optimization hints
"""
from typing import Dict, Any, List, Optional, Set
from datetime import datetime, timedelta
from loguru import logger
import json
import hashlib
from pathlib import Path


class SchemaCache:
    """
    Advanced schema cache with validation and suggestions.
    """

    def __init__(
        self,
        cache_dir: str = "./data/schema_cache",
        ttl_seconds: int = 3600
    ):
        """
        Initialize schema cache.

        Args:
            cache_dir: Directory to store cache files
            ttl_seconds: Cache time-to-live in seconds
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = timedelta(seconds=ttl_seconds)
        self._memory_cache: Dict[str, Any] = {}
        self._cache_timestamps: Dict[str, datetime] = {}

        logger.info(f"Schema cache initialized with TTL: {ttl_seconds}s")

    def get_schema(self, cache_key: str = "default") -> Optional[Dict[str, Any]]:
        """
        Get schema from cache.

        Args:
            cache_key: Cache identifier

        Returns:
            Cached schema or None if expired/missing
        """
        # Check memory cache first
        if cache_key in self._memory_cache:
            timestamp = self._cache_timestamps.get(cache_key)
            if timestamp and datetime.now() - timestamp < self.ttl:
                logger.debug(f"Schema cache hit (memory): {cache_key}")
                return self._memory_cache[cache_key]
            else:
                # Expired
                del self._memory_cache[cache_key]
                del self._cache_timestamps[cache_key]

        # Check disk cache
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)

                # Check timestamp
                cached_time = datetime.fromisoformat(data.get("timestamp", ""))
                if datetime.now() - cached_time < self.ttl:
                    schema = data.get("schema")
                    # Load into memory cache
                    self._memory_cache[cache_key] = schema
                    self._cache_timestamps[cache_key] = cached_time
                    logger.debug(f"Schema cache hit (disk): {cache_key}")
                    return schema
                else:
                    logger.debug(f"Schema cache expired: {cache_key}")
                    cache_file.unlink()  # Delete expired cache
            except Exception as e:
                logger.warning(f"Error reading cache: {e}")

        return None

    def set_schema(
        self,
        schema: Dict[str, Any],
        cache_key: str = "default"
    ) -> bool:
        """
        Store schema in cache.

        Args:
            schema: Schema to cache
            cache_key: Cache identifier

        Returns:
            True if successful
        """
        try:
            timestamp = datetime.now()

            # Store in memory
            self._memory_cache[cache_key] = schema
            self._cache_timestamps[cache_key] = timestamp

            # Store on disk
            cache_file = self.cache_dir / f"{cache_key}.json"
            with open(cache_file, 'w') as f:
                json.dump({
                    "timestamp": timestamp.isoformat(),
                    "schema": schema
                }, f, indent=2)

            logger.debug(f"Schema cached: {cache_key}")
            return True

        except Exception as e:
            logger.error(f"Error caching schema: {e}")
            return False

    def invalidate(self, cache_key: Optional[str] = None):
        """
        Invalidate cache.

        Args:
            cache_key: Specific cache to invalidate, or None for all
        """
        if cache_key:
            # Invalidate specific cache
            self._memory_cache.pop(cache_key, None)
            self._cache_timestamps.pop(cache_key, None)
            cache_file = self.cache_dir / f"{cache_key}.json"
            if cache_file.exists():
                cache_file.unlink()
            logger.info(f"Cache invalidated: {cache_key}")
        else:
            # Invalidate all
            self._memory_cache.clear()
            self._cache_timestamps.clear()
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()
            logger.info("All caches invalidated")


class SchemaValidator:
    """
    Validate and suggest corrections for schema references.
    """

    def __init__(self, schema: Dict[str, Any]):
        """
        Initialize validator with schema.

        Args:
            schema: Database schema
        """
        self.schema = schema
        self._build_indexes()

    def _build_indexes(self):
        """Build lookup indexes for fast validation."""
        self.tables: Set[str] = set()
        self.columns: Dict[str, Set[str]] = {}  # table -> columns
        self.all_columns: Set[str] = set()

        if "tables" in self.schema:
            for table_name, table_info in self.schema["tables"].items():
                self.tables.add(table_name.lower())
                columns = {col["name"].lower() for col in table_info.get("columns", [])}
                self.columns[table_name.lower()] = columns
                self.all_columns.update(columns)

        logger.debug(f"Schema index built: {len(self.tables)} tables, {len(self.all_columns)} columns")

    def validate_table(self, table_name: str) -> Dict[str, Any]:
        """
        Validate table name.

        Args:
            table_name: Table name to validate

        Returns:
            Validation result with suggestions
        """
        table_lower = table_name.lower()

        if table_lower in self.tables:
            return {
                "valid": True,
                "table": table_name
            }

        # Find similar tables
        suggestions = self._find_similar(table_lower, self.tables)

        return {
            "valid": False,
            "table": table_name,
            "error": f"Table '{table_name}' not found",
            "suggestions": suggestions
        }

    def validate_column(
        self,
        table_name: str,
        column_name: str
    ) -> Dict[str, Any]:
        """
        Validate column exists in table.

        Args:
            table_name: Table name
            column_name: Column name

        Returns:
            Validation result with suggestions
        """
        table_lower = table_name.lower()
        column_lower = column_name.lower()

        # First validate table
        table_valid = self.validate_table(table_name)
        if not table_valid["valid"]:
            return table_valid

        # Check column
        if table_lower in self.columns:
            if column_lower in self.columns[table_lower]:
                return {
                    "valid": True,
                    "table": table_name,
                    "column": column_name
                }

            # Find similar columns in this table
            suggestions = self._find_similar(
                column_lower,
                self.columns[table_lower]
            )

            return {
                "valid": False,
                "table": table_name,
                "column": column_name,
                "error": f"Column '{column_name}' not found in table '{table_name}'",
                "suggestions": suggestions
            }

        return {
            "valid": False,
            "error": f"Table '{table_name}' has no columns defined"
        }

    def suggest_columns(
        self,
        partial_name: str,
        table_name: Optional[str] = None,
        limit: int = 5
    ) -> List[str]:
        """
        Suggest column names based on partial input.

        Args:
            partial_name: Partial column name
            table_name: Optional table to limit search
            limit: Max suggestions

        Returns:
            List of suggested column names
        """
        partial_lower = partial_name.lower()

        if table_name:
            # Search in specific table
            table_lower = table_name.lower()
            if table_lower in self.columns:
                search_space = self.columns[table_lower]
            else:
                return []
        else:
            # Search all columns
            search_space = self.all_columns

        # Find matches
        matches = [
            col for col in search_space
            if partial_lower in col
        ]

        # Sort by relevance
        matches.sort(key=lambda x: (
            x.startswith(partial_lower),  # Prefix matches first
            len(x),  # Shorter names first
            x
        ), reverse=True)

        return matches[:limit]

    def _find_similar(
        self,
        target: str,
        candidates: Set[str],
        limit: int = 3
    ) -> List[str]:
        """
        Find similar strings using edit distance.

        Args:
            target: String to match
            candidates: Possible matches
            limit: Max suggestions

        Returns:
            List of similar strings
        """
        from difflib import get_close_matches

        matches = get_close_matches(
            target,
            candidates,
            n=limit,
            cutoff=0.6
        )

        return matches

    def get_column_type(
        self,
        table_name: str,
        column_name: str
    ) -> Optional[str]:
        """
        Get data type of column.

        Args:
            table_name: Table name
            column_name: Column name

        Returns:
            Data type or None
        """
        table_lower = table_name.lower()

        if "tables" in self.schema and table_lower in self.schema["tables"]:
            table_info = self.schema["tables"][table_lower]
            for col in table_info.get("columns", []):
                if col["name"].lower() == column_name.lower():
                    return col.get("type")

        return None

    def validate_query_columns(
        self,
        query: str
    ) -> Dict[str, Any]:
        """
        Validate columns referenced in SQL query.

        Args:
            query: SQL query string

        Returns:
            Validation results
        """
        import re

        # Simple regex to extract table.column references
        pattern = r'(\w+)\.(\w+)'
        matches = re.findall(pattern, query)

        results = {
            "valid": True,
            "issues": [],
            "warnings": []
        }

        for table, column in matches:
            validation = self.validate_column(table, column)
            if not validation["valid"]:
                results["valid"] = False
                results["issues"].append({
                    "table": table,
                    "column": column,
                    "error": validation.get("error"),
                    "suggestions": validation.get("suggestions", [])
                })

        return results


class QueryOptimizer:
    """
    Provide query optimization hints based on schema.
    """

    def __init__(self, schema: Dict[str, Any]):
        """
        Initialize optimizer.

        Args:
            schema: Database schema
        """
        self.schema = schema
        self.validator = SchemaValidator(schema)

    def analyze_query(self, query: str) -> Dict[str, Any]:
        """
        Analyze query for optimization opportunities.

        Args:
            query: SQL query

        Returns:
            Analysis with optimization hints
        """
        hints = []
        warnings = []

        query_lower = query.lower()

        # Check for SELECT *
        if "select *" in query_lower:
            hints.append({
                "type": "performance",
                "message": "Avoid SELECT * - specify only needed columns",
                "severity": "medium"
            })

        # Check for missing WHERE clause
        if "where" not in query_lower and "join" not in query_lower:
            warnings.append({
                "type": "data_volume",
                "message": "Query may return large result set - consider adding WHERE clause",
                "severity": "low"
            })

        # Check for ORDER BY without LIMIT
        if "order by" in query_lower and "limit" not in query_lower:
            hints.append({
                "type": "performance",
                "message": "Consider adding LIMIT to ORDER BY queries",
                "severity": "low"
            })

        # Check for multiple JOINs
        join_count = query_lower.count("join")
        if join_count > 3:
            hints.append({
                "type": "complexity",
                "message": f"Query has {join_count} joins - consider simplifying or using CTEs",
                "severity": "medium"
            })

        return {
            "query": query,
            "hints": hints,
            "warnings": warnings,
            "complexity_score": self._calculate_complexity(query)
        }

    def _calculate_complexity(self, query: str) -> int:
        """Calculate query complexity score (0-10)."""
        score = 0
        query_lower = query.lower()

        # Add points for various operations
        score += query_lower.count("join") * 2
        score += query_lower.count("subquery") * 3
        score += query_lower.count("case when") * 1
        score += query_lower.count("group by") * 1
        score += query_lower.count("having") * 2

        return min(score, 10)


# Global instances
_schema_cache = None
_schema_validator = None


def get_schema_cache() -> SchemaCache:
    """Get global schema cache instance."""
    global _schema_cache
    if _schema_cache is None:
        _schema_cache = SchemaCache()
    return _schema_cache


def get_schema_validator(schema: Dict[str, Any]) -> SchemaValidator:
    """Get schema validator for given schema."""
    return SchemaValidator(schema)


def get_query_optimizer(schema: Dict[str, Any]) -> QueryOptimizer:
    """Get query optimizer for given schema."""
    return QueryOptimizer(schema)
