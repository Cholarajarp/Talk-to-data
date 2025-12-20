"""
SQL Generator Agent - Converts plans to optimized SQL queries.

Responsibilities:
- Generate SQL from natural language + schema context
- Enforce read-only operations (no UPDATE/DELETE/DROP)
- Validate column names and table references
- Optimize queries for performance
- Explain SQL in plain English
"""
from typing import Dict, Any, Optional
from loguru import logger
import sqlparse
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.config import settings
from backend.utils.query_validator import QueryValidator


class SQLGeneratorAgent:
    """
    Agent specialized in generating safe, optimized SQL queries.

    Key features:
    - Schema-aware SQL generation
    - Safety validation (read-only)
    - Performance optimization
    - Natural language explanation
    """

    def __init__(self):
        """Initialize SQL Generator Agent."""
        self.llm = self._initialize_llm()
        self.validator = QueryValidator()

        # Blocked SQL keywords
        self.blocked_keywords = [
            "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE",
            "INSERT", "CREATE", "REPLACE", "RENAME", "GRANT", "REVOKE"
        ]

        logger.info("SQL Generator Agent initialized")

    def _initialize_llm(self):
        """Initialize LLM for SQL generation."""
        provider = settings.llm_provider

        if provider == "openai":
            return ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0  # Deterministic for SQL
            )
        elif provider == "anthropic":
            return ChatAnthropic(
                model=settings.anthropic_model,
                api_key=settings.anthropic_api_key,
                temperature=0
            )
        elif provider == "gemini":
            return ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                temperature=0
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    async def generate_sql(
        self,
        user_question: str,
        schema_context: Dict[str, Any],
        plan_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate SQL query from natural language question.

        Args:
            user_question: User's natural language question
            schema_context: Relevant schema from Schema Agent
            plan_context: Optional planning context from Planner Agent

        Returns:
            Dict with SQL query, explanation, and metadata
        """
        try:
            logger.info(f"Generating SQL for: {user_question}")

            # Build prompt with schema context
            prompt = self._build_sql_prompt(
                user_question,
                schema_context,
                plan_context
            )

            # Generate SQL using LLM
            messages = [
                SystemMessage(content=self._get_system_prompt()),
                HumanMessage(content=prompt)
            ]

            response = await self.llm.ainvoke(messages)
            sql_text = response.content

            # Parse response to extract SQL and explanation
            sql_query, explanation = self._parse_sql_response(sql_text)

            # Validate SQL
            validation = self.validate_sql(sql_query, schema_context)

            if not validation["valid"]:
                logger.warning(f"SQL validation failed: {validation['errors']}")
                return {
                    "success": False,
                    "error": "Generated SQL failed validation",
                    "validation_errors": validation["errors"],
                    "sql": sql_query
                }

            # Format SQL
            formatted_sql = self._format_sql(sql_query)

            return {
                "success": True,
                "sql": formatted_sql,
                "raw_sql": sql_query,
                "explanation": explanation,
                "validation": validation,
                "complexity": self._assess_complexity(formatted_sql),
                "estimated_performance": self._estimate_performance(formatted_sql, schema_context)
            }

        except Exception as e:
            logger.error(f"Error generating SQL: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _get_system_prompt(self) -> str:
        """Get system prompt for SQL generation."""
        return """You are an expert SQL query generator specializing in SQLite.

Your responsibilities:
1. Generate accurate, efficient SQL queries
2. Use ONLY the tables and columns provided in the schema
3. Follow SQLite syntax and best practices
4. Generate READ-ONLY queries (SELECT statements only)
5. Explain the query in plain English

Rules:
- NEVER use UPDATE, DELETE, DROP, ALTER, INSERT, or other write operations
- ALWAYS verify column names exist in the provided schema
- Use appropriate JOINs when multiple tables are needed
- Include WHERE clauses to filter data when relevant
- Use GROUP BY for aggregations
- Use ORDER BY for sorting
- Use LIMIT for top/bottom queries
- Handle NULL values appropriately
- Use CAST for type conversions when needed

Output format:
```sql
-- Your SQL query here
SELECT ...
```

**Explanation:**
A clear explanation of what the query does and why.

**Key Points:**
- List important aspects of the query
- Explain any complex logic
- Note any assumptions made"""

    def _build_sql_prompt(
        self,
        user_question: str,
        schema_context: Dict[str, Any],
        plan_context: Optional[str] = None
    ) -> str:
        """Build comprehensive prompt for SQL generation."""
        # Extract schema information
        schema_text = self._format_schema(schema_context)

        prompt = f"""Generate a SQL query to answer this question:

**Question:** {user_question}

**Available Schema:**
{schema_text}
"""

        if plan_context:
            prompt += f"""
**Planning Context:**
{plan_context}
"""

        prompt += """
**Requirements:**
1. Use ONLY the tables and columns listed above
2. Generate a SELECT query (read-only)
3. Optimize for performance
4. Handle edge cases (NULL values, etc.)
5. Provide clear explanation

Generate the SQL query now."""

        return prompt

    def _format_schema(self, schema_context: Dict[str, Any]) -> str:
        """Format schema context for prompt."""
        if not schema_context.get("schema"):
            return "No schema available"

        schema_lines = []
        for table_name, table_info in schema_context["schema"].items():
            schema_lines.append(f"\nTable: {table_name}")
            schema_lines.append(f"Columns:")

            for col in table_info.get("columns", []):
                col_line = f"  - {col['name']} ({col['type']})"
                if col.get("primary_key"):
                    col_line += " [PRIMARY KEY]"
                if col.get("foreign_key"):
                    col_line += f" [FOREIGN KEY -> {col['foreign_key']}]"
                schema_lines.append(col_line)

        return "\n".join(schema_lines)

    def _parse_sql_response(self, response_text: str) -> tuple[str, str]:
        """
        Parse LLM response to extract SQL and explanation.

        Args:
            response_text: Raw LLM response

        Returns:
            Tuple of (sql_query, explanation)
        """
        sql_query = ""
        explanation = ""

        # Extract SQL from code blocks
        if "```sql" in response_text:
            parts = response_text.split("```sql")
            if len(parts) > 1:
                sql_part = parts[1].split("```")[0]
                sql_query = sql_part.strip()

                # Extract explanation (text after SQL block)
                remaining = response_text.split("```")[-1]
                explanation = remaining.strip()
        elif "```" in response_text:
            # Generic code block
            parts = response_text.split("```")
            if len(parts) >= 3:
                sql_query = parts[1].strip()
                explanation = parts[2].strip()
        else:
            # No code blocks, try to find SELECT statement
            lines = response_text.split("\n")
            sql_lines = []
            explanation_lines = []
            in_sql = False

            for line in lines:
                if "SELECT" in line.upper() and not in_sql:
                    in_sql = True
                if in_sql and line.strip() and not line.startswith("**"):
                    sql_lines.append(line)
                elif not in_sql or (in_sql and line.startswith("**")):
                    explanation_lines.append(line)

            sql_query = "\n".join(sql_lines).strip()
            explanation = "\n".join(explanation_lines).strip()

        # Clean up
        sql_query = sql_query.replace("**", "").strip()

        if not explanation:
            explanation = "SQL query generated successfully."

        return sql_query, explanation

    def validate_sql(
        self,
        sql_query: str,
        schema_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate SQL query for safety and correctness.

        Args:
            sql_query: SQL query to validate
            schema_context: Schema context for validation

        Returns:
            Validation result
        """
        errors = []
        warnings = []

        # Check for blocked keywords
        sql_upper = sql_query.upper()
        for keyword in self.blocked_keywords:
            if keyword in sql_upper:
                errors.append(f"Blocked operation detected: {keyword}")

        # Validate using QueryValidator
        validation = self.validator.validate_query(sql_query)

        if not validation["valid"]:
            errors.extend(validation.get("errors", []))

        warnings.extend(validation.get("warnings", []))

        # Validate table names
        schema_tables = set(schema_context.get("schema", {}).keys())
        try:
            parsed = sqlparse.parse(sql_query)
            if parsed:
                tokens = parsed[0].tokens
                # Simple table name extraction (could be more sophisticated)
                for token in tokens:
                    if token.ttype is None and hasattr(token, 'tokens'):
                        for subtoken in token.tokens:
                            if subtoken.ttype in (sqlparse.tokens.Name, None):
                                potential_table = str(subtoken).strip()
                                if potential_table and not any(c in potential_table for c in [' ', '(', ')', ',']):
                                    if potential_table.lower() not in [t.lower() for t in schema_tables] and \
                                       potential_table.upper() not in ['SELECT', 'FROM', 'WHERE', 'JOIN', 'ON', 'AND', 'OR', 'GROUP', 'BY', 'ORDER', 'LIMIT']:
                                        if len(potential_table) > 2:  # Avoid single letters
                                            warnings.append(f"Table '{potential_table}' not found in schema")
        except Exception as e:
            logger.debug(f"Error in table validation: {e}")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "safe": len(errors) == 0
        }

    def _format_sql(self, sql_query: str) -> str:
        """Format SQL query for readability."""
        try:
            formatted = sqlparse.format(
                sql_query,
                reindent=True,
                keyword_case='upper',
                identifier_case='lower'
            )
            return formatted
        except Exception as e:
            logger.warning(f"Error formatting SQL: {e}")
            return sql_query

    def _assess_complexity(self, sql_query: str) -> str:
        """Assess query complexity."""
        sql_upper = sql_query.upper()

        complexity_score = 0

        # Count complexity indicators
        if "JOIN" in sql_upper:
            complexity_score += sql_upper.count("JOIN") * 2
        if "SUBQUERY" in sql_upper or "SELECT" in sql_query[10:]:  # Nested SELECT
            complexity_score += 3
        if "GROUP BY" in sql_upper:
            complexity_score += 1
        if "HAVING" in sql_upper:
            complexity_score += 2
        if "UNION" in sql_upper:
            complexity_score += 2
        if "WINDOW" in sql_upper or "OVER" in sql_upper:
            complexity_score += 3

        if complexity_score == 0:
            return "simple"
        elif complexity_score <= 3:
            return "moderate"
        else:
            return "complex"

    def _estimate_performance(
        self,
        sql_query: str,
        schema_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Estimate query performance."""
        sql_upper = sql_query.upper()

        performance = {
            "estimated_speed": "fast",
            "notes": []
        }

        # Check for full table scans
        if "WHERE" not in sql_upper and "LIMIT" not in sql_upper:
            performance["notes"].append("No WHERE clause - may scan full table")
            performance["estimated_speed"] = "slow"

        # Check for multiple joins
        join_count = sql_upper.count("JOIN")
        if join_count > 2:
            performance["notes"].append(f"Multiple JOINs ({join_count}) - may be slow on large datasets")
            performance["estimated_speed"] = "moderate"

        # Check for aggregations
        if "GROUP BY" in sql_upper:
            performance["notes"].append("Aggregation query - performance depends on data volume")

        # Check for LIMIT
        if "LIMIT" in sql_upper:
            performance["notes"].append("LIMIT clause helps performance")

        return performance

    async def explain_sql(self, sql_query: str) -> str:
        """
        Generate plain English explanation of SQL query.

        Args:
            sql_query: SQL query to explain

        Returns:
            Natural language explanation
        """
        prompt = f"""Explain this SQL query in plain English, as if talking to a business user:

```sql
{sql_query}
```

Provide a clear, concise explanation without technical jargon."""

        messages = [
            SystemMessage(content="You are a data analyst explaining SQL queries to business users."),
            HumanMessage(content=prompt)
        ]

        response = await self.llm.ainvoke(messages)
        return response.content

    async def optimize_sql(
        self,
        sql_query: str,
        schema_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Suggest optimizations for SQL query.

        Args:
            sql_query: SQL query to optimize
            schema_context: Schema context

        Returns:
            Optimized query and suggestions
        """
        prompt = f"""Analyze this SQL query and suggest optimizations:

```sql
{sql_query}
```

Schema:
{self._format_schema(schema_context)}

Provide:
1. Optimized version of the query (if improvements possible)
2. List of specific optimization suggestions
3. Expected performance impact"""

        messages = [
            SystemMessage(content="You are a SQL performance optimization expert."),
            HumanMessage(content=prompt)
        ]

        response = await self.llm.ainvoke(messages)

        return {
            "success": True,
            "original_query": sql_query,
            "suggestions": response.content
        }


# Global instance
sql_generator_agent = None


def get_sql_generator_agent() -> SQLGeneratorAgent:
    """Get or create SQL generator agent singleton."""
    global sql_generator_agent
    if sql_generator_agent is None:
        sql_generator_agent = SQLGeneratorAgent()
    return sql_generator_agent

