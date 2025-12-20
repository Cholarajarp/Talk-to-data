"""
SQL Query Validator - Prevents SQL injection and ensures read-only queries.
"""
import re
from typing import Tuple
import sqlparse
from loguru import logger


class QueryValidator:
    """Validates SQL queries for security and safety."""

    # Dangerous SQL keywords that should be blocked
    DANGEROUS_KEYWORDS = [
        "INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER",
        "TRUNCATE", "EXEC", "EXECUTE", "GRANT", "REVOKE"
    ]

    # Allowed keywords for read-only queries
    ALLOWED_KEYWORDS = ["SELECT", "WITH", "FROM", "WHERE", "JOIN", "GROUP", "ORDER", "LIMIT"]

    def validate(self, query: str) -> Tuple[bool, str]:
        """
        Validate a SQL query for security.

        Args:
            query: SQL query string to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not query or not query.strip():
            return False, "Query cannot be empty"

        # Normalize query
        normalized_query = query.upper().strip()

        # Check for dangerous keywords
        is_safe, error = self._check_dangerous_keywords(normalized_query)
        if not is_safe:
            return False, error

        # Validate query structure
        is_valid, error = self._validate_structure(query)
        if not is_valid:
            return False, error

        # Check for common SQL injection patterns
        is_safe, error = self._check_injection_patterns(query)
        if not is_safe:
            return False, error

        return True, "Query is valid"

    def _check_dangerous_keywords(self, query: str) -> Tuple[bool, str]:
        """Check for dangerous SQL keywords."""
        for keyword in self.DANGEROUS_KEYWORDS:
            # Use word boundaries to avoid false positives
            pattern = r'\b' + keyword + r'\b'
            if re.search(pattern, query):
                return False, f"Dangerous keyword detected: {keyword}. Only SELECT queries are allowed."

        return True, ""

    def _validate_structure(self, query: str) -> Tuple[bool, str]:
        """Validate query structure using sqlparse."""
        try:
            # Parse the query
            parsed = sqlparse.parse(query)

            if not parsed:
                return False, "Invalid SQL syntax"

            # Check that it's a SELECT statement
            statement = parsed[0]
            if statement.get_type() != "SELECT":
                return False, "Only SELECT queries are allowed"

            return True, ""

        except Exception as e:
            logger.error(f"Query parsing error: {e}")
            return False, f"Invalid SQL syntax: {str(e)}"

    def _check_injection_patterns(self, query: str) -> Tuple[bool, str]:
        """Check for common SQL injection patterns."""
        # Patterns that might indicate SQL injection
        suspicious_patterns = [
            r"--",  # SQL comments
            r"/\*.*\*/",  # Multi-line comments
            r";\s*DROP",  # Statement chaining
            r";\s*DELETE",
            r";\s*INSERT",
            r"UNION.*SELECT",  # Union-based injection (but allow legitimate UNION)
            r"1\s*=\s*1",  # Always true conditions
            r"OR\s+1\s*=\s*1",
            r"'\s*OR\s*'.*'\s*=\s*'",  # String-based injection
        ]

        query_upper = query.upper()

        for pattern in suspicious_patterns:
            if re.search(pattern, query_upper, re.IGNORECASE):
                # Allow legitimate UNION in SELECT queries
                if pattern == r"UNION.*SELECT" and "UNION" in query_upper and "SELECT" in query_upper:
                    # Basic check - allow if it's a legitimate UNION SELECT
                    if not re.search(r";\s*UNION", query_upper):
                        continue

                logger.warning(f"Suspicious pattern detected: {pattern}")
                return False, "Query contains potentially unsafe patterns"

        return True, ""

    def sanitize(self, query: str) -> str:
        """
        Sanitize a query by removing comments and extra whitespace.

        Args:
            query: SQL query to sanitize

        Returns:
            Sanitized query string
        """
        # Remove SQL comments
        query = re.sub(r'--.*$', '', query, flags=re.MULTILINE)
        query = re.sub(r'/\*.*?\*/', '', query, flags=re.DOTALL)

        # Normalize whitespace
        query = ' '.join(query.split())

        return query.strip()

    def add_row_limit(self, query: str, max_rows: int = 1000) -> str:
        """
        Add a LIMIT clause to a query if not present.

        Args:
            query: SQL query
            max_rows: Maximum number of rows to return

        Returns:
            Query with LIMIT clause
        """
        query_upper = query.upper()

        # Check if LIMIT already exists
        if "LIMIT" in query_upper:
            # Extract existing limit and ensure it's not too high
            match = re.search(r'LIMIT\s+(\d+)', query_upper)
            if match:
                existing_limit = int(match.group(1))
                if existing_limit <= max_rows:
                    return query
                # Replace with max_rows
                query = re.sub(
                    r'LIMIT\s+\d+',
                    f'LIMIT {max_rows}',
                    query,
                    flags=re.IGNORECASE
                )
                return query

        # Add LIMIT clause
        query = query.rstrip(';').strip()
        return f"{query} LIMIT {max_rows}"


# Global validator instance
query_validator = QueryValidator()

