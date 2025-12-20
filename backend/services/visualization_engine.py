"""
Visualization Engine for automatic chart type selection.
Analyzes query results and suggests appropriate visualizations.
"""
from typing import Dict, Any, List
from loguru import logger


class VisualizationEngine:
    """Automatically determines the best visualization for query results."""

    def analyze_and_suggest(
        self,
        columns: List[str],
        data: List[Dict[str, Any]],
        row_count: int
    ) -> Dict[str, Any]:
        """
        Analyze query results and suggest visualization.

        Args:
            columns: List of column names
            data: Query result data
            row_count: Number of rows

        Returns:
            Dictionary with chart type, config, and data
        """
        if not data or row_count == 0:
            return self._create_table_only_response(columns, data)

        # Analyze data structure
        analysis = self._analyze_data_structure(columns, data)

        # Determine best chart type
        chart_type = self._determine_chart_type(analysis)

        # Prepare chart configuration
        chart_config = self._prepare_chart_config(
            chart_type,
            columns,
            data,
            analysis
        )

        return {
            "success": True,
            "chart_type": chart_type,
            "chart_config": chart_config,
            "show_table": True,
            "analysis": analysis
        }

    def _analyze_data_structure(
        self,
        columns: List[str],
        data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze the structure and types of data."""
        if not data:
            return {}

        analysis = {
            "column_count": len(columns),
            "row_count": len(data),
            "column_types": {},
            "has_time_series": False,
            "has_categorical": False,
            "has_numeric": False
        }

        # Analyze each column
        for col in columns:
            sample_values = [row[col] for row in data[:10] if row.get(col) is not None]

            if not sample_values:
                analysis["column_types"][col] = "unknown"
                continue

            col_type = self._infer_column_type(sample_values)
            analysis["column_types"][col] = col_type

            if col_type == "date":
                analysis["has_time_series"] = True
            elif col_type == "categorical":
                analysis["has_categorical"] = True
            elif col_type == "numeric":
                analysis["has_numeric"] = True

        return analysis

    def _infer_column_type(self, values: List[Any]) -> str:
        """Infer the type of a column from sample values."""
        if not values:
            return "unknown"

        sample = values[0]

        # Check for numeric types
        if isinstance(sample, (int, float)):
            return "numeric"

        # Check for date/time
        if isinstance(sample, str):
            # Simple date detection
            date_keywords = ["date", "month", "year", "day", "time"]
            if any(keyword in str(sample).lower() for keyword in date_keywords):
                return "date"

            # Check if it's a year
            if sample.isdigit() and len(sample) == 4:
                return "date"

        # Default to categorical
        return "categorical"

    def _determine_chart_type(self, analysis: Dict[str, Any]) -> str:
        """
        Determine the best chart type based on data analysis.

        Rules:
        - Time series data → Line chart
        - Categorical + Numeric (aggregated) → Bar chart
        - Single numeric aggregation → Metric/Table
        - Multiple categories with percentages → Pie chart
        - General tabular data → Table
        """
        if analysis["row_count"] == 0:
            return "table"

        # Single row result - show as metric or table
        if analysis["row_count"] == 1:
            return "table"

        # Time series detection
        if analysis["has_time_series"] and analysis["has_numeric"]:
            return "line"

        # Categorical + Numeric = Bar chart
        if analysis["has_categorical"] and analysis["has_numeric"]:
            # If few categories (< 10) and looks like percentages, use pie
            if analysis["row_count"] <= 10:
                # Check if numeric values sum to ~100 (percentage distribution)
                return "bar"  # Default to bar, can be customized
            return "bar"

        # Default to table for complex data
        return "table"

    def _prepare_chart_config(
        self,
        chart_type: str,
        columns: List[str],
        data: List[Dict[str, Any]],
        analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare chart configuration based on chart type."""
        if chart_type == "table":
            return self._prepare_table_config(columns, data)
        elif chart_type == "bar":
            return self._prepare_bar_chart_config(columns, data, analysis)
        elif chart_type == "line":
            return self._prepare_line_chart_config(columns, data, analysis)
        elif chart_type == "pie":
            return self._prepare_pie_chart_config(columns, data, analysis)
        else:
            return self._prepare_table_config(columns, data)

    def _prepare_table_config(
        self,
        columns: List[str],
        data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Prepare configuration for table display."""
        return {
            "type": "table",
            "columns": columns,
            "data": data
        }

    def _prepare_bar_chart_config(
        self,
        columns: List[str],
        data: List[Dict[str, Any]],
        analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare configuration for bar chart."""
        # Find categorical and numeric columns
        categorical_col = None
        numeric_col = None

        for col in columns:
            if analysis["column_types"].get(col) == "categorical" and not categorical_col:
                categorical_col = col
            elif analysis["column_types"].get(col) == "numeric" and not numeric_col:
                numeric_col = col

        # Fallback to first two columns
        if not categorical_col:
            categorical_col = columns[0]
        if not numeric_col:
            numeric_col = columns[-1] if len(columns) > 1 else columns[0]

        labels = [str(row[categorical_col]) for row in data]
        values = [float(row[numeric_col]) if row[numeric_col] is not None else 0 for row in data]

        return {
            "type": "bar",
            "labels": labels,
            "datasets": [{
                "label": numeric_col,
                "data": values,
                "backgroundColor": "rgba(54, 162, 235, 0.6)",
                "borderColor": "rgba(54, 162, 235, 1)",
                "borderWidth": 1
            }],
            "options": {
                "responsive": True,
                "plugins": {
                    "legend": {"display": True},
                    "title": {"display": True, "text": f"{numeric_col} by {categorical_col}"}
                }
            }
        }

    def _prepare_line_chart_config(
        self,
        columns: List[str],
        data: List[Dict[str, Any]],
        analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare configuration for line chart."""
        # Find date and numeric columns
        date_col = None
        numeric_col = None

        for col in columns:
            if analysis["column_types"].get(col) == "date" and not date_col:
                date_col = col
            elif analysis["column_types"].get(col) == "numeric" and not numeric_col:
                numeric_col = col

        # Fallback
        if not date_col:
            date_col = columns[0]
        if not numeric_col:
            numeric_col = columns[-1] if len(columns) > 1 else columns[0]

        labels = [str(row[date_col]) for row in data]
        values = [float(row[numeric_col]) if row[numeric_col] is not None else 0 for row in data]

        return {
            "type": "line",
            "labels": labels,
            "datasets": [{
                "label": numeric_col,
                "data": values,
                "borderColor": "rgba(75, 192, 192, 1)",
                "backgroundColor": "rgba(75, 192, 192, 0.2)",
                "tension": 0.1,
                "fill": True
            }],
            "options": {
                "responsive": True,
                "plugins": {
                    "legend": {"display": True},
                    "title": {"display": True, "text": f"{numeric_col} Over Time"}
                }
            }
        }

    def _prepare_pie_chart_config(
        self,
        columns: List[str],
        data: List[Dict[str, Any]],
        analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare configuration for pie chart."""
        # Similar to bar chart but with different styling
        categorical_col = columns[0]
        numeric_col = columns[-1] if len(columns) > 1 else columns[0]

        labels = [str(row[categorical_col]) for row in data]
        values = [float(row[numeric_col]) if row[numeric_col] is not None else 0 for row in data]

        # Generate colors
        colors = self._generate_colors(len(labels))

        return {
            "type": "pie",
            "labels": labels,
            "datasets": [{
                "data": values,
                "backgroundColor": colors,
                "borderWidth": 1
            }],
            "options": {
                "responsive": True,
                "plugins": {
                    "legend": {"display": True, "position": "right"},
                    "title": {"display": True, "text": f"{numeric_col} Distribution"}
                }
            }
        }

    def _generate_colors(self, count: int) -> List[str]:
        """Generate distinct colors for charts."""
        base_colors = [
            "rgba(255, 99, 132, 0.6)",
            "rgba(54, 162, 235, 0.6)",
            "rgba(255, 206, 86, 0.6)",
            "rgba(75, 192, 192, 0.6)",
            "rgba(153, 102, 255, 0.6)",
            "rgba(255, 159, 64, 0.6)",
            "rgba(199, 199, 199, 0.6)",
            "rgba(83, 102, 255, 0.6)"
        ]

        # Repeat colors if needed
        return (base_colors * ((count // len(base_colors)) + 1))[:count]

    def _create_table_only_response(
        self,
        columns: List[str],
        data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create response for table-only display."""
        return {
            "success": True,
            "chart_type": "table",
            "chart_config": self._prepare_table_config(columns, data),
            "show_table": True,
            "analysis": {}
        }


# Global visualization engine instance
viz_engine = VisualizationEngine()

