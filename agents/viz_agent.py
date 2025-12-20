"""
Visualization Agent - Recommends and generates chart configurations.

Responsibilities:
- Analyze data to determine best visualization type
- Generate chart configuration (JSON)
- Optimize visualizations for readability
- Support multiple chart types (bar, line, pie, scatter, etc.)
"""
from typing import Dict, Any, List, Optional
from loguru import logger
import pandas as pd
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
import json

from backend.config import settings


class VisualizationAgent:
    """
    Agent specialized in visualization recommendation and configuration.

    Capabilities:
    - Smart chart type selection
    - Chart.js configuration generation
    - Color scheme optimization
    - Accessibility considerations
    """

    def __init__(self):
        """Initialize Visualization Agent."""
        self.llm = self._initialize_llm()

        # Supported chart types
        self.chart_types = {
            "bar": "Bar chart - for comparing categories",
            "line": "Line chart - for trends over time",
            "pie": "Pie chart - for part-to-whole relationships",
            "doughnut": "Doughnut chart - like pie but with center hole",
            "scatter": "Scatter plot - for correlations",
            "area": "Area chart - for cumulative trends",
            "horizontal_bar": "Horizontal bar - for long category names",
            "radar": "Radar chart - for multivariate comparison"
        }

        logger.info("Visualization Agent initialized")

    def _initialize_llm(self):
        """Initialize LLM for visualization decisions."""
        provider = settings.llm_provider

        if provider == "openai":
            return ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0.2
            )
        elif provider == "anthropic":
            return ChatAnthropic(
                model=settings.anthropic_model,
                api_key=settings.anthropic_api_key,
                temperature=0.2
            )
        elif provider == "gemini":
            return ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                temperature=0.2
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    async def recommend_visualization(
        self,
        query_results: List[Dict[str, Any]],
        user_question: str,
        sql_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Recommend best visualization type and generate configuration.

        Args:
            query_results: Query result data
            user_question: Original user question
            sql_query: Optional SQL query context

        Returns:
            Dict with chart type, config, and reasoning
        """
        try:
            logger.info("Generating visualization recommendation")

            if not query_results or len(query_results) == 0:
                return {
                    "success": False,
                    "error": "No data to visualize"
                }

            # Convert to DataFrame for analysis
            df = pd.DataFrame(query_results)

            # Analyze data structure
            data_analysis = self._analyze_data_structure(df)

            # Get LLM recommendation
            recommendation = await self._get_llm_recommendation(
                df,
                user_question,
                data_analysis
            )

            # Generate chart configuration
            chart_config = self._generate_chart_config(
                df,
                recommendation["chart_type"],
                data_analysis
            )

            return {
                "success": True,
                "chart_type": recommendation["chart_type"],
                "reasoning": recommendation["reasoning"],
                "config": chart_config,
                "data_analysis": data_analysis,
                "alternative_charts": recommendation.get("alternatives", [])
            }

        except Exception as e:
            logger.error(f"Error recommending visualization: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _analyze_data_structure(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze data structure to inform visualization choice."""
        analysis = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": list(df.columns),
            "numeric_columns": [],
            "categorical_columns": [],
            "date_columns": [],
            "has_time_series": False,
            "category_count": 0,
            "data_shape": "single" if len(df.columns) == 2 else "multi"
        }

        # Classify columns
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                analysis["numeric_columns"].append(col)
            elif pd.api.types.is_datetime64_any_dtype(df[col]):
                analysis["date_columns"].append(col)
                analysis["has_time_series"] = True
            else:
                analysis["categorical_columns"].append(col)
                unique_count = df[col].nunique()
                analysis["category_count"] = max(analysis["category_count"], unique_count)

        # Detect patterns
        if len(analysis["date_columns"]) > 0:
            analysis["pattern"] = "time_series"
        elif len(analysis["numeric_columns"]) >= 2:
            analysis["pattern"] = "correlation"
        elif len(analysis["categorical_columns"]) > 0 and len(analysis["numeric_columns"]) > 0:
            analysis["pattern"] = "categorical_comparison"
        else:
            analysis["pattern"] = "simple"

        return analysis

    async def _get_llm_recommendation(
        self,
        df: pd.DataFrame,
        user_question: str,
        data_analysis: Dict[str, Any]
    ) -> Dict[str, str]:
        """Get chart type recommendation from LLM."""
        # Prepare data sample
        sample_data = df.head(5).to_dict('records')

        prompt = f"""Recommend the best chart type for this data:

**User Question:** {user_question}

**Data Structure:**
- Rows: {data_analysis['row_count']}
- Columns: {', '.join(data_analysis['columns'])}
- Numeric columns: {', '.join(data_analysis['numeric_columns'])}
- Categorical columns: {', '.join(data_analysis['categorical_columns'])}
- Pattern: {data_analysis['pattern']}

**Sample Data:**
{json.dumps(sample_data, indent=2)}

**Available Chart Types:**
{chr(10).join([f"- {k}: {v}" for k, v in self.chart_types.items()])}

Respond in this exact format:
CHART_TYPE: [your choice]
REASONING: [brief explanation]
ALTERNATIVES: [comma-separated alternative chart types]"""

        messages = [
            SystemMessage(content="You are a data visualization expert choosing the best chart type."),
            HumanMessage(content=prompt)
        ]

        response = await self.llm.ainvoke(messages)

        # Parse response
        return self._parse_recommendation_response(response.content)

    def _parse_recommendation_response(self, response_text: str) -> Dict[str, Any]:
        """Parse LLM recommendation response."""
        result = {
            "chart_type": "bar",  # default
            "reasoning": "Default recommendation",
            "alternatives": []
        }

        lines = response_text.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith("CHART_TYPE:"):
                chart_type = line.split(":", 1)[1].strip().lower()
                if chart_type in self.chart_types:
                    result["chart_type"] = chart_type
            elif line.startswith("REASONING:"):
                result["reasoning"] = line.split(":", 1)[1].strip()
            elif line.startswith("ALTERNATIVES:"):
                alts = line.split(":", 1)[1].strip()
                result["alternatives"] = [a.strip() for a in alts.split(",") if a.strip()]

        return result

    def _generate_chart_config(
        self,
        df: pd.DataFrame,
        chart_type: str,
        data_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate Chart.js configuration.

        Args:
            df: Data to visualize
            chart_type: Type of chart
            data_analysis: Data structure analysis

        Returns:
            Chart.js configuration object
        """
        # Determine labels and data
        labels, datasets = self._prepare_chart_data(df, chart_type, data_analysis)

        # Generate color scheme
        colors = self._generate_color_scheme(len(datasets))

        # Apply colors to datasets
        for i, dataset in enumerate(datasets):
            if chart_type in ["pie", "doughnut"]:
                dataset["backgroundColor"] = colors
                dataset["borderColor"] = ["#ffffff"] * len(colors)
            else:
                dataset["backgroundColor"] = colors[i % len(colors)]
                dataset["borderColor"] = colors[i % len(colors)]
                dataset["borderWidth"] = 2

        # Build config
        config = {
            "type": chart_type,
            "data": {
                "labels": labels,
                "datasets": datasets
            },
            "options": self._generate_chart_options(chart_type, data_analysis)
        }

        return config

    def _prepare_chart_data(
        self,
        df: pd.DataFrame,
        chart_type: str,
        data_analysis: Dict[str, Any]
    ) -> tuple[List[str], List[Dict[str, Any]]]:
        """Prepare labels and datasets for chart."""
        # Simple heuristic: first column as labels, rest as data
        if len(df.columns) < 2:
            # Single column - use index as labels
            labels = [str(i) for i in range(len(df))]
            datasets = [{
                "label": df.columns[0],
                "data": df.iloc[:, 0].tolist()
            }]
        else:
            # Multiple columns
            label_col = df.columns[0]
            labels = df[label_col].astype(str).tolist()

            datasets = []
            for col in df.columns[1:]:
                if pd.api.types.is_numeric_dtype(df[col]):
                    datasets.append({
                        "label": col,
                        "data": df[col].tolist()
                    })

        # Limit data points for readability
        if len(labels) > 50:
            logger.warning(f"Too many data points ({len(labels)}), limiting to 50")
            labels = labels[:50]
            for dataset in datasets:
                dataset["data"] = dataset["data"][:50]

        return labels, datasets

    def _generate_color_scheme(self, count: int) -> List[str]:
        """Generate aesthetically pleasing color scheme."""
        # Professional color palette
        base_colors = [
            "#3b82f6",  # Blue
            "#10b981",  # Green
            "#f59e0b",  # Orange
            "#ef4444",  # Red
            "#8b5cf6",  # Purple
            "#ec4899",  # Pink
            "#14b8a6",  # Teal
            "#f97316",  # Deep orange
            "#06b6d4",  # Cyan
            "#84cc16",  # Lime
        ]

        # If we need more colors than available, cycle through
        colors = []
        for i in range(count):
            colors.append(base_colors[i % len(base_colors)])

        return colors

    def _generate_chart_options(
        self,
        chart_type: str,
        data_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate Chart.js options."""
        base_options = {
            "responsive": True,
            "maintainAspectRatio": False,
            "plugins": {
                "legend": {
                    "display": True,
                    "position": "top"
                },
                "tooltip": {
                    "enabled": True,
                    "mode": "index",
                    "intersect": False
                }
            }
        }

        # Chart-specific options
        if chart_type in ["bar", "line", "area"]:
            base_options["scales"] = {
                "y": {
                    "beginAtZero": True,
                    "grid": {
                        "display": True
                    }
                },
                "x": {
                    "grid": {
                        "display": False
                    }
                }
            }

        if chart_type == "line":
            base_options["elements"] = {
                "line": {
                    "tension": 0.4  # Smooth curves
                }
            }

        if chart_type in ["pie", "doughnut"]:
            base_options["plugins"]["legend"]["position"] = "right"

        return base_options

    async def generate_multiple_charts(
        self,
        query_results: List[Dict[str, Any]],
        user_question: str
    ) -> Dict[str, Any]:
        """
        Generate multiple chart options for user to choose from.

        Args:
            query_results: Query results
            user_question: User question

        Returns:
            Dict with multiple chart configurations
        """
        try:
            df = pd.DataFrame(query_results)
            data_analysis = self._analyze_data_structure(df)

            # Generate configs for different chart types
            charts = []

            # Determine appropriate chart types
            appropriate_types = self._get_appropriate_chart_types(data_analysis)

            for chart_type in appropriate_types[:3]:  # Top 3
                config = self._generate_chart_config(df, chart_type, data_analysis)
                charts.append({
                    "type": chart_type,
                    "config": config,
                    "description": self.chart_types.get(chart_type, "")
                })

            return {
                "success": True,
                "charts": charts,
                "recommended_index": 0
            }

        except Exception as e:
            logger.error(f"Error generating multiple charts: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _get_appropriate_chart_types(
        self,
        data_analysis: Dict[str, Any]
    ) -> List[str]:
        """Determine appropriate chart types based on data structure."""
        pattern = data_analysis.get("pattern", "simple")

        if pattern == "time_series":
            return ["line", "area", "bar"]
        elif pattern == "correlation":
            return ["scatter", "line", "bar"]
        elif pattern == "categorical_comparison":
            if data_analysis["category_count"] <= 7:
                return ["bar", "pie", "doughnut"]
            else:
                return ["bar", "horizontal_bar", "line"]
        else:
            return ["bar", "line", "pie"]


# Global instance
viz_agent = None


def get_viz_agent() -> VisualizationAgent:
    """Get or create visualization agent singleton."""
    global viz_agent
    if viz_agent is None:
        viz_agent = VisualizationAgent()
    return viz_agent

