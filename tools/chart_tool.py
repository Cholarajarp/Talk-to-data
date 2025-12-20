"""
LangChain Tool for Chart Generation.

This tool allows agents to generate chart configurations for data visualization.
"""
from typing import Optional, Type, List, Dict, Any
try:
    from langchain.tools import BaseTool
except Exception:  # pragma: no cover - fallback for environments without langchain
    # Minimal fallback BaseTool so the module can be type-checked / linted
    class BaseTool:
        name: str = ""
        description: str = ""
        args_schema = None

        def _run(self, *args, **kwargs):
            raise NotImplementedError()

        async def _arun(self, *args, **kwargs):
            raise NotImplementedError()
from pydantic import BaseModel, Field
from loguru import logger
import json
import asyncio

from agents.viz_agent import get_viz_agent


class GenerateChartInput(BaseModel):
    """Input schema for chart generation tool."""
    data: str = Field(description="JSON string of data to visualize")
    question: str = Field(description="Original user question for context")
    chart_type: Optional[str] = Field(default=None, description="Specific chart type if known (bar, line, pie, etc.)")


class GenerateChartTool(BaseTool):
    """Tool for generating chart configurations."""

    name: str = "generate_chart_config"
    description: str = """
    Generate a chart configuration for visualizing query results.
    The agent will automatically select the best chart type based on the data structure.
    
    Input: 
    - data: JSON string of query results
    - question: Original user question
    - chart_type: (optional) specific chart type
    
    Output: Chart.js configuration as JSON
    
    Supported chart types:
    - bar: For comparing categories
    - line: For trends over time
    - pie: For part-to-whole relationships
    - scatter: For correlations
    """
    # Use a direct reference to the pydantic model class to avoid
    # metaclass/type conflicts when subclassing BaseTool.
    args_schema: Type[BaseModel] = GenerateChartInput

    async def _generate_chart_from_results(self, query_results: Any, question: str) -> str:
        """Async helper to generate chart output from parsed query results."""
        viz_agent = get_viz_agent()
        result = await viz_agent.recommend_visualization(query_results, question)

        if not result.get("success"):
            return f"Error generating chart: {result.get('error', 'Unknown error')}"

        output = f"Chart Type: {result['chart_type']}\n"
        output += f"Reasoning: {result.get('reasoning', 'N/A')}\n\n"
        output += f"Configuration:\n{json.dumps(result['config'], indent=2)}\n"

        if result.get('alternative_charts'):
            output += f"\nAlternative chart types: {', '.join(result['alternative_charts'])}\n"

        return output

    def _run(
        self,
        data: str,
        question: str,
        chart_type: Optional[str] = None,

    ) -> str:
        """Generate chart configuration synchronously."""
        try:
            # Parse data
            query_results = json.loads(data)

            if not query_results:
                return "Error: No data provided for visualization"

            # Run async helper in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            output = loop.run_until_complete(
                self._generate_chart_from_results(query_results, question)
            )
            loop.close()

            return output

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON data: {e}")
            return f"Error: Invalid JSON data - {str(e)}"
        except Exception as e:
            logger.error(f"Error generating chart: {e}")
            return f"Error: {str(e)}"

    async def _arun(
        self,
        data: str,
        question: str,
        chart_type: Optional[str] = None,

    ) -> str:
        """Generate chart configuration asynchronously."""
        try:
            # Parse data
            query_results = json.loads(data)

            if not query_results:
                return "Error: No data provided for visualization"

            return await self._generate_chart_from_results(query_results, question)

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON data: {e}")
            return f"Error: Invalid JSON data - {str(e)}"
        except Exception as e:
            logger.error(f"Error generating chart: {e}")
            return f"Error: {str(e)}"


class RecommendChartTypeInput(BaseModel):
    """Input schema for chart type recommendation."""
    data_description: str = Field(description="Description of data structure and content")
    question: str = Field(description="User's question or analysis goal")


class RecommendChartTypeTool(BaseTool):
    """Tool for recommending chart type without generating full config."""

    name: str = "recommend_chart_type"
    description: str = """
    Recommend the best chart type for given data without generating full configuration.
    Use this for quick recommendations.
    
    Input:
    - data_description: Brief description of data
    - question: User's question
    
    Output: Recommended chart type with reasoning
    """
    # Use a direct reference to the pydantic model class to avoid
    # metaclass/type conflicts when subclassing BaseTool.
    args_schema: Type[BaseModel] = RecommendChartTypeInput

    def _run(
        self,
        data_description: str,
        question: str,

    ) -> str:
        """Recommend chart type synchronously."""
        try:
            # Simple rule-based recommendation
            desc_lower = data_description.lower()
            question_lower = question.lower()

            recommendation = "bar"  # default
            reasoning = "Default choice for general comparisons"

            # Time series detection
            if any(word in desc_lower or word in question_lower for word in ["time", "date", "trend", "over", "month", "year"]):
                recommendation = "line"
                reasoning = "Line chart is best for showing trends over time"

            # Part-to-whole
            elif any(word in question_lower for word in ["percentage", "proportion", "distribution", "share"]):
                recommendation = "pie"
                reasoning = "Pie chart effectively shows proportions of a whole"

            # Correlation
            elif any(word in question_lower for word in ["correlation", "relationship", "vs", "against"]):
                recommendation = "scatter"
                reasoning = "Scatter plot best shows relationships between variables"

            # Ranking
            elif any(word in question_lower for word in ["top", "bottom", "rank", "best", "worst"]):
                recommendation = "bar"
                reasoning = "Bar chart clearly shows rankings and comparisons"

            output = f"Recommended Chart Type: {recommendation}\n"
            output += f"Reasoning: {reasoning}\n"
            output += f"\nData: {data_description}\n"
            output += f"Question: {question}\n"

            return output

        except Exception as e:
            logger.error(f"Error recommending chart type: {e}")
            return f"Error: {str(e)}"

    async def _arun(
        self,
        data_description: str,
        question: str,

    ) -> str:
        """Recommend chart type asynchronously."""
        # The synchronous implementation is sufficient for async usage here.
        return self._run(data_description, question)


# Export tool instances
generate_chart_tool = GenerateChartTool()
recommend_chart_type_tool = RecommendChartTypeTool()


def get_chart_tools():
    """Get all chart-related tools."""
    return [
        generate_chart_tool,
        recommend_chart_type_tool
    ]

