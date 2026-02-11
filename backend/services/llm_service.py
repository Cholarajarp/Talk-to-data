"""
LLM Service for SQL generation and insights.
Supports OpenAI, Anthropic, and Google Gemini providers.
"""
from typing import Dict, Any, Optional
from loguru import logger
from backend.config import settings

# Try importing LLM providers with proper error handling
try:
    import openai
    OPENAI_AVAILABLE = True
except Exception as e:
    OPENAI_AVAILABLE = False
    logger.warning(f"OpenAI not available: {e}")

try:
    from anthropic import Anthropic
    ANTHROPIC_AVAILABLE = True
except Exception as e:
    ANTHROPIC_AVAILABLE = False
    logger.warning(f"Anthropic not available: {e}")

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except Exception as e:
    GEMINI_AVAILABLE = False
    logger.warning(f"Gemini not available: {e}")


class LLMService:
    """Service for interacting with LLM providers."""

    def __init__(self):
        """Initialize LLM client based on configuration."""
        self.provider = settings.llm_provider

        if self.provider == "openai":
            if not OPENAI_AVAILABLE:
                logger.error("OpenAI provider selected but not available")
                raise ImportError("OpenAI SDK not available. Check Python version compatibility.")
            if not settings.openai_api_key:
                logger.warning("OpenAI API key not configured")

            # Use new OpenAI client
            self.client = openai.OpenAI(api_key=settings.openai_api_key)
        elif self.provider == "anthropic":
            if not ANTHROPIC_AVAILABLE:
                logger.error("Anthropic provider selected but not available")
                raise ImportError("Anthropic SDK not available. Check Python version compatibility.")
            if not settings.anthropic_api_key:
                logger.warning("Anthropic API key not configured")
            self.client = Anthropic(api_key=settings.anthropic_api_key)
        elif self.provider == "gemini":
            if not GEMINI_AVAILABLE:
                logger.error(f"Gemini provider selected but not available. Python 3.14 not supported. Use Python 3.11-3.13.")
                raise ImportError(f"Google Generative AI SDK not compatible with Python 3.14. Please use Python 3.11, 3.12, or 3.13.")
            if not settings.gemini_api_key:
                logger.warning("Gemini API key not configured")
            genai.configure(api_key=settings.gemini_api_key)
            # Use configured Gemini model from settings (supports 2.0-flash-exp, 2.0-pro, 1.5-pro, etc.)
            self.client = genai.GenerativeModel(settings.gemini_model)
            logger.info(f"Initialized Gemini with model: {settings.gemini_model}")

        logger.info(f"LLM Service initialized with provider: {self.provider}")

    def generate_sql(
        self,
        question: str,
        schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate SQL query from natural language question.

        Args:
            question: Natural language question
            schema: Database schema information

        Returns:
            Dictionary with SQL query and explanation
        """
        try:
            # Build schema context
            schema_text = self._format_schema_for_prompt(schema)

            # Create prompt
            prompt = self._create_sql_generation_prompt(question, schema_text)

            # Generate SQL using LLM
            if self.provider == "openai":
                response = self._generate_openai(prompt)
            elif self.provider == "anthropic":
                response = self._generate_anthropic(prompt)
            else:  # gemini
                response = self._generate_gemini(prompt)

            # Parse response
            sql_query, explanation = self._parse_sql_response(response)

            return {
                "success": True,
                "sql": sql_query,
                "explanation": explanation,
                "provider": self.provider
            }

        except Exception as e:
            logger.error(f"SQL generation failed: {e}")
            return {
                "success": False,
                "sql": "",
                "explanation": "",
                "error": str(e)
            }

    def generate_insights(
        self,
        question: str,
        sql: str,
        results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate business insights from query results.

        Args:
            question: Original question
            sql: Executed SQL query
            results: Query results

        Returns:
            Dictionary with insights and summary
        """
        try:
            # Create insights prompt
            prompt = self._create_insights_prompt(question, sql, results)

            # Generate insights using LLM
            if self.provider == "openai":
                response = self._generate_openai(prompt, temperature=0.7)
            elif self.provider == "anthropic":
                response = self._generate_anthropic(prompt, temperature=0.7)
            else:  # gemini
                response = self._generate_gemini(prompt, temperature=0.7)

            # Parse insights
            insights = self._parse_insights_response(response)

            return {
                "success": True,
                "insights": insights["bullet_points"],
                "summary": insights["summary"],
                "provider": self.provider
            }

        except Exception as e:
            logger.error(f"Insight generation failed: {e}")
            return {
                "success": False,
                "insights": [],
                "summary": "",
                "error": str(e)
            }

    def _format_schema_for_prompt(self, schema: Dict[str, Any]) -> str:
        """Format database schema for LLM prompt."""
        tables = schema.get("tables", {})
        schema_lines = ["Database Schema:"]

        for table_name, table_info in tables.items():
            schema_lines.append(f"\nTable: {table_name}")
            schema_lines.append("Columns:")

            for column in table_info["columns"]:
                nullable = "NULL" if column["nullable"] else "NOT NULL"
                pk = " PRIMARY KEY" if column.get("primary_key") else ""
                schema_lines.append(
                    f"  - {column['name']}: {column['type']} {nullable}{pk}"
                )

            if table_info["foreign_keys"]:
                schema_lines.append("Foreign Keys:")
                for fk in table_info["foreign_keys"]:
                    schema_lines.append(
                        f"  - {fk['column']} -> {fk['referenced_table']}.{fk['referenced_column']}"
                    )

        return "\n".join(schema_lines)

    def _create_sql_generation_prompt(self, question: str, schema: str) -> str:
        """Create prompt for SQL generation."""
        return f"""You are an expert SQL query generator. Given a database schema and a natural language question, generate a valid SQL query.

{schema}

User Question: {question}

Instructions:
1. Generate a valid SQL SELECT query that answers the question
2. Use proper JOIN syntax when multiple tables are needed
3. Include appropriate WHERE, GROUP BY, ORDER BY, and LIMIT clauses
4. Return only SELECT queries (no INSERT, UPDATE, DELETE, DROP)
5. Use clear column aliases for calculated fields
6. Optimize for readability and performance

Respond in the following format:
SQL:
<your SQL query here>

EXPLANATION:
<brief explanation of what the query does>
"""

    def _create_insights_prompt(
        self,
        question: str,
        sql: str,
        results: Dict[str, Any]
    ) -> str:
        """Create prompt for insights generation."""
        data_summary = f"Returned {results.get('row_count', 0)} rows"

        # Include sample data if available
        sample_data = ""
        if results.get("data"):
            sample_rows = results["data"][:5]
            sample_data = f"\nSample Results:\n{sample_rows}"

        return f"""You are a business analyst. Analyze the following SQL query results and provide actionable insights.

User Question: {question}

SQL Query: {sql}

Results: {data_summary}{sample_data}

Please provide:
1. 3-5 key bullet point insights
2. A brief executive summary (2-3 sentences)

Focus on:
- Trends and patterns
- Notable outliers or anomalies
- Business implications
- Actionable recommendations

Format your response as:
INSIGHTS:
- <insight 1>
- <insight 2>
- <insight 3>

SUMMARY:
<executive summary>
"""

    def _generate_openai(self, prompt: str, temperature: float = 0.1) -> str:
        """Generate response using OpenAI."""
        try:
            response = self.client.chat.completions.create(
                model=settings.openai_model or "gpt-4",
                messages=[
                    {"role": "system", "content": "You are a helpful SQL and data analysis expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=1000
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise

    def _generate_anthropic(self, prompt: str, temperature: float = 0.1) -> str:
        """Generate response using Anthropic Claude."""
        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1000,
                temperature=temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return response.content[0].text.strip()

        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise

    def _generate_gemini(self, prompt: str, temperature: float = 0.1) -> str:
        """Generate response using Google Gemini."""
        try:
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": 1000,
            }

            response = self.client.generate_content(
                prompt,
                generation_config=generation_config
            )

            return response.text.strip()

        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise

    def _parse_sql_response(self, response: str) -> tuple[str, str]:
        """Parse SQL query and explanation from LLM response."""
        sql = ""
        explanation = ""

        lines = response.split("\n")
        in_sql = False
        in_explanation = False

        for line in lines:
            if "SQL:" in line.upper():
                in_sql = True
                in_explanation = False
                continue
            elif "EXPLANATION:" in line.upper():
                in_sql = False
                in_explanation = True
                continue

            if in_sql and line.strip():
                sql += line + "\n"
            elif in_explanation and line.strip():
                explanation += line + " "

        return sql.strip(), explanation.strip()

    def _parse_insights_response(self, response: str) -> Dict[str, Any]:
        """Parse insights and summary from LLM response."""
        insights = []
        summary = ""

        lines = response.split("\n")
        in_insights = False
        in_summary = False

        for line in lines:
            if "INSIGHTS:" in line.upper():
                in_insights = True
                in_summary = False
                continue
            elif "SUMMARY:" in line.upper():
                in_insights = False
                in_summary = True
                continue

            if in_insights and line.strip().startswith("-"):
                insights.append(line.strip()[1:].strip())
            elif in_summary and line.strip():
                summary += line.strip() + " "

        return {
            "bullet_points": insights,
            "summary": summary.strip()
        }


# Global LLM service instance
llm_service = LLMService()

