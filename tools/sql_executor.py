"""
LangChain Tool for SQL Execution.

This tool allows agents to execute validated SQL queries safely.
"""
from typing import Optional, Type, List, Dict, Any
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
from loguru import logger
import json

from database.db_manager import db_manager
from backend.utils.query_validator import QueryValidator


class SQLExecuteInput(BaseModel):
    """Input schema for SQL execution tool."""
    sql_query: str = Field(description="SQL query to execute (must be SELECT only)")
    limit: int = Field(default=100, description="Maximum number of rows to return")


class SQLExecuteTool(BaseTool):
    """Tool for executing SQL queries safely."""

    name: str = "execute_sql_query"
    description: str = """
    Execute a SQL query against the database.
    IMPORTANT: Only SELECT queries are allowed. No INSERT, UPDATE, DELETE, DROP, etc.
    
    Input: SQL query (string)
    Output: Query results as JSON
    
    Safety rules:
    - Only SELECT statements allowed
    - Query is validated before execution
    - Results are limited to prevent memory issues
    
    Example input:
    "SELECT customer_id, first_name, last_name FROM customers LIMIT 10"
    """
    args_schema: Type[BaseModel] = SQLExecuteInput
    validator: QueryValidator = QueryValidator()

    def _run(
        self,
        sql_query: str,
        limit: int = 100,

    ) -> str:
        """Execute SQL query synchronously."""
        try:
            logger.info(f"Executing SQL: {sql_query[:100]}...")

            # Validate query
            validation = self.validator.validate_query(sql_query)
            if not validation["valid"]:
                return f"Query validation failed: {', '.join(validation['errors'])}"

            # Execute query
            result = db_manager.execute_query(sql_query)

            if not result.get("success"):
                return f"Query execution failed: {result.get('error', 'Unknown error')}"

            # Format results
            rows = result.get("data", [])
            columns = result.get("columns", [])
            row_count = len(rows)

            # Limit results
            if row_count > limit:
                rows = rows[:limit]
                truncated = True
            else:
                truncated = False

            output = {
                "success": True,
                "row_count": row_count,
                "returned_rows": len(rows),
                "columns": columns,
                "data": rows,
                "truncated": truncated,
                "execution_time": result.get("execution_time", 0)
            }

            # Convert to readable string
            output_str = f"Query executed successfully!\n"
            output_str += f"Rows returned: {row_count}"
            if truncated:
                output_str += f" (showing first {limit})"
            output_str += f"\nExecution time: {result.get('execution_time', 0):.3f}s\n\n"

            if rows:
                output_str += "Sample results (first 5 rows):\n"
                for i, row in enumerate(rows[:5]):
                    output_str += f"Row {i+1}: {json.dumps(row)}\n"
            else:
                output_str += "No rows returned.\n"

            return output_str

        except Exception as e:
            logger.error(f"Error executing SQL: {e}")
            return f"Error executing query: {str(e)}"

    async def _arun(
        self,
        sql_query: str,
        limit: int = 100,

    ) -> str:
        """Execute SQL query asynchronously."""
        # For now, use sync version (can be enhanced with async DB access)
        return self._run(sql_query, limit, run_manager)


class ValidateSQLInput(BaseModel):
    """Input schema for SQL validation tool."""
    sql_query: str = Field(description="SQL query to validate")


class ValidateSQLTool(BaseTool):
    """Tool for validating SQL queries without executing them."""

    name: str = "validate_sql_query"
    description: str = """
    Validate a SQL query for safety and correctness without executing it.
    Use this to check if a query is safe before execution.
    
    Input: SQL query (string)
    Output: Validation result with errors/warnings
    """
    args_schema: Type[BaseModel] = ValidateSQLInput
    validator: QueryValidator = QueryValidator()

    def _run(
        self,
        sql_query: str,

    ) -> str:
        """Validate SQL query synchronously."""
        try:
            validation = self.validator.validate_query(sql_query)

            output = f"Validation result: {'✓ VALID' if validation['valid'] else '✗ INVALID'}\n\n"

            if validation.get("errors"):
                output += "Errors:\n"
                for error in validation["errors"]:
                    output += f"  - {error}\n"

            if validation.get("warnings"):
                output += "Warnings:\n"
                for warning in validation["warnings"]:
                    output += f"  - {warning}\n"

            if validation["valid"] and not validation.get("warnings"):
                output += "No issues found. Query is safe to execute.\n"

            return output

        except Exception as e:
            logger.error(f"Error validating SQL: {e}")
            return f"Error during validation: {str(e)}"

    async def _arun(
        self,
        sql_query: str,

    ) -> str:
        """Validate SQL query asynchronously."""
        return self._run(sql_query, run_manager)


class ExplainSQLInput(BaseModel):
    """Input schema for SQL explanation tool."""
    sql_query: str = Field(description="SQL query to explain")


class ExplainSQLTool(BaseTool):
    """Tool for getting execution plan of SQL query."""

    name: str = "explain_sql_query"
    description: str = """
    Get the execution plan for a SQL query to understand how it will be executed.
    Use this to optimize query performance.
    
    Input: SQL query (string)
    Output: Query execution plan
    """
    args_schema: Type[BaseModel] = ExplainSQLInput

    def _run(
        self,
        sql_query: str,

    ) -> str:
        """Get SQL execution plan synchronously."""
        try:
            # SQLite EXPLAIN QUERY PLAN
            explain_query = f"EXPLAIN QUERY PLAN {sql_query}"
            result = db_manager.execute_query(explain_query)

            if not result.get("success"):
                return f"Error getting execution plan: {result.get('error', 'Unknown error')}"

            output = "Query Execution Plan:\n\n"

            for row in result.get("data", []):
                output += f"{json.dumps(row)}\n"

            return output

        except Exception as e:
            logger.error(f"Error explaining SQL: {e}")
            return f"Error: {str(e)}"

    async def _arun(
        self,
        sql_query: str,

    ) -> str:
        """Get SQL execution plan asynchronously."""
        return self._run(sql_query, run_manager)


# Export tool instances
sql_execute_tool = SQLExecuteTool()
validate_sql_tool = ValidateSQLTool()
explain_sql_tool = ExplainSQLTool()


def get_sql_tools():
    """Get all SQL-related tools."""
    return [
        sql_execute_tool,
        validate_sql_tool,
        explain_sql_tool
    ]

