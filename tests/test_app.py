"""
Tests for Talk to Data application.
"""
import pytest
from fastapi.testclient import TestClient
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app
from backend.utils.query_validator import query_validator
from database.db_manager import db_manager


client = TestClient(app)


class TestAPI:
    """Test API endpoints."""

    def test_health_check(self):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_get_schema(self):
        """Test schema endpoint."""
        response = client.get("/api/schema")
        assert response.status_code == 200
        data = response.json()
        assert "tables" in data
        assert isinstance(data["tables"], dict)

    def test_query_generation(self):
        """Test SQL query generation."""
        # Note: This requires a valid API key
        response = client.post(
            "/api/query",
            json={"question": "Show all customers"}
        )
        assert response.status_code == 200
        # May fail without API key


class TestQueryValidator:
    """Test query validator."""

    def test_valid_select_query(self):
        """Test validation of valid SELECT query."""
        query = "SELECT * FROM customers LIMIT 10"
        is_valid, message = query_validator.validate(query)
        assert is_valid is True

    def test_invalid_delete_query(self):
        """Test rejection of DELETE query."""
        query = "DELETE FROM customers WHERE id = 1"
        is_valid, message = query_validator.validate(query)
        assert is_valid is False
        assert "DELETE" in message or "Dangerous" in message

    def test_invalid_drop_query(self):
        """Test rejection of DROP query."""
        query = "DROP TABLE customers"
        is_valid, message = query_validator.validate(query)
        assert is_valid is False

    def test_sql_injection_pattern(self):
        """Test detection of SQL injection patterns."""
        query = "SELECT * FROM users WHERE id = 1 OR 1=1"
        is_valid, message = query_validator.validate(query)
        # Should either detect injection or parse as invalid
        assert is_valid is False or "injection" in message.lower()

    def test_add_row_limit(self):
        """Test automatic row limit addition."""
        query = "SELECT * FROM customers"
        limited = query_validator.add_row_limit(query, 100)
        assert "LIMIT" in limited.upper()
        assert "100" in limited


class TestDatabase:
    """Test database operations."""

    def test_database_connection(self):
        """Test database connection."""
        schema = db_manager.get_schema()
        assert schema.get("success") is True
        assert len(schema.get("tables", {})) > 0

    def test_query_execution(self):
        """Test query execution."""
        result = db_manager.execute_query("SELECT COUNT(*) as count FROM customers")
        assert result.get("success") is True
        assert len(result.get("data", [])) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

