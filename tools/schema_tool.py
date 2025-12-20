"""
LangChain Tool for Schema Retrieval.

This tool allows agents to search and retrieve database schema information using RAG.
"""
from typing import Optional, Type
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
from loguru import logger
import asyncio

from agents.schema_agent import get_schema_agent


def _run_sync(coro):
    """Run an async coroutine in a fresh event loop and return the result."""
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        try:
            loop.close()
        except Exception:
            pass

class SchemaSearchInput(BaseModel):
    """Input schema for schema search tool."""
    query: str = Field(description="Natural language query to search for relevant database schema")
    top_k: int = Field(default=5, description="Number of relevant schema elements to retrieve")


class SchemaSearchTool(BaseTool):
    """Tool for searching database schema using RAG."""

    name: str = "search_database_schema"
    description: str = """
    Search the database schema to find relevant tables and columns.
    Use this tool when you need to understand what data is available.
    
    Input: A natural language description of what data you're looking for
    Output: Relevant tables, columns, and their descriptions
    
    Example inputs:
    - "customer information"
    - "sales and revenue data"
    - "product inventory"
    """
    args_schema: Type[BaseModel] = SchemaSearchInput

    def _format_schema_result(self, result):
        """Format the schema search result."""
        if not result.get("success"):
            return f"Error: {result.get('error', 'Unknown error')}"

        # Format result for agent
        output = f"Found {len(result['relevant_tables'])} relevant tables:\n\n"

        for table_name in result['relevant_tables']:
            table_schema = result['schema'].get(table_name, {})
            output += f"**{table_name}**\n"

            columns = table_schema.get('columns', [])
            for col in columns[:10]:  # Limit columns shown
                output += f"  - {col['name']} ({col['type']})"
                if col.get('primary_key'):
                    output += " [PK]"
                if col.get('foreign_key'):
                    output += f" [FK: {col['foreign_key']}]"
                output += "\n"

            output += "\n"

        if result.get('context'):
            output += f"\nContext: {result['context']}\n"

        return output

    def _run(
        self,
        query: str,
        top_k: int = 5,

    ) -> str:
        """Execute schema search synchronously."""
        try:
            schema_agent = get_schema_agent()

            # Run async method in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(
                schema_agent.retrieve_schema(query, top_k)
            )
            loop.close()

            return self._format_schema_result(result)

        except Exception as e:
            logger.error(f"Error in schema search tool: {e}")
            return f"Error searching schema: {str(e)}"

    async def _arun(
        self,
        query: str,
        top_k: int = 5,

    ) -> str:
        """Execute schema search asynchronously."""
        try:
            schema_agent = get_schema_agent()
            result = await schema_agent.retrieve_schema(query, top_k)

            return self._format_schema_result(result)

        except Exception as e:
            logger.error(f"Error in schema search tool: {e}")
            return f"Error searching schema: {str(e)}"


class GetTableListInput(BaseModel):
    """Input schema for get table list tool."""
    pass


class GetTableListTool(BaseTool):
    """Tool for getting list of all available tables."""

    name: str = "get_table_list"
    description: str = """
    Get a complete list of all available database tables.
    Use this when you need to know what tables exist in the database.
    
    Input: None required
    Output: List of table names
    """
    args_schema: Type[BaseModel] = GetTableListInput

    def _run(
        self,

    ) -> str:
        """Get table list synchronously."""
        try:
            schema_agent = get_schema_agent()
            tables = schema_agent.get_all_tables()

            if not tables:
                return "No tables found in database"

            output = f"Available tables ({len(tables)}):\n"
            for table in tables:
                output += f"  - {table}\n"

            return output

        except Exception as e:
            logger.error(f"Error getting table list: {e}")
            return f"Error: {str(e)}"

    async def _arun(
        self,

    ) -> str:
        """Get table list asynchronously."""
        return self._run(run_manager)


class ExplainTableInput(BaseModel):
    """Input schema for explain table tool."""
    table_name: str = Field(description="Name of the table to explain")


class ExplainTableTool(BaseTool):
    """Tool for getting detailed explanation of a specific table."""

    name: str = "explain_table"
    description: str = """
    Get detailed information about a specific database table.
    Use this when you need to understand what a specific table contains.
    
    Input: Table name
    Output: Detailed table description, columns, and business context
    """
    args_schema: Type[BaseModel] = ExplainTableInput

    def _run(
        self,
        table_name: str,

    ) -> str:
        """Explain table synchronously."""
        try:
            schema_agent = get_schema_agent()

            # Run async method in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(
                schema_agent.explain_schema(table_name)
            )
            loop.close()

            if not result.get("success"):
                return f"Error: {result.get('error', 'Unknown error')}"

            output = f"**Table: {table_name}**\n\n"
            output += f"{result.get('explanation', 'No explanation available')}\n\n"

            table_info = result.get('table_info', {})
            if table_info.get('columns'):
                output += "Columns:\n"
                for col in table_info['columns']:
                    output += f"  - {col['name']} ({col['type']}): {col['description']}\n"

            return output

        except Exception as e:
            logger.error(f"Error explaining table: {e}")
            return f"Error: {str(e)}"

    async def _arun(
        self,
        table_name: str,

    ) -> str:
        """Explain table asynchronously."""
        try:
            schema_agent = get_schema_agent()
            result = await schema_agent.explain_schema(table_name)

            if not result.get("success"):
                return f"Error: {result.get('error', 'Unknown error')}"

            output = f"**Table: {table_name}**\n\n"
            output += f"{result.get('explanation', 'No explanation available')}\n\n"

            table_info = result.get('table_info', {})
            if table_info.get('columns'):
                output += "Columns:\n"
                for col in table_info['columns']:
                    output += f"  - {col['name']} ({col['type']}): {col['description']}\n"

            return output

        except Exception as e:
            logger.error(f"Error explaining table: {e}")
            return f"Error: {str(e)}"


# Export tool instances
schema_search_tool = SchemaSearchTool()
get_table_list_tool = GetTableListTool()
explain_table_tool = ExplainTableTool()


def get_schema_tools():
    """Get all schema-related tools."""
    return [
        schema_search_tool,
        get_table_list_tool,
        explain_table_tool
    ]

