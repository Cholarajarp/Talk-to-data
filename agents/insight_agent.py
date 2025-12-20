"""
Insight Agent - Analyzes query results and generates business insights.

Responsibilities:
- Analyze SQL query results
- Detect trends, patterns, anomalies
- Calculate key metrics
- Generate executive summaries
- Suggest follow-up questions
"""
from typing import Dict, Any, List, Optional
from loguru import logger
import pandas as pd
import numpy as np
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.config import settings


class InsightAgent:
    """
    Agent specialized in data analysis and insight generation.

    Capabilities:
    - Statistical analysis
    - Trend detection
    - Anomaly detection
    - Business insight generation
    - Recommendation engine
    """

    def __init__(self):
        """Initialize Insight Agent."""
        self.llm = self._initialize_llm()
        logger.info("Insight Agent initialized")

    def _initialize_llm(self):
        """Initialize LLM for insight generation."""
        provider = settings.llm_provider

        if provider == "openai":
            return ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0.3  # Slightly creative for insights
            )
        elif provider == "anthropic":
            return ChatAnthropic(
                model=settings.anthropic_model,
                api_key=settings.anthropic_api_key,
                temperature=0.3
            )
        elif provider == "gemini":
            return ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                temperature=0.3
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    async def generate_insights(
        self,
        query_results: List[Dict[str, Any]],
        user_question: str,
        sql_query: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive insights from query results.

        Args:
            query_results: List of result rows
            user_question: Original user question
            sql_query: SQL query that was executed
            metadata: Optional execution metadata

        Returns:
            Dict with insights, statistics, and recommendations
        """
        try:
            logger.info(f"Generating insights for {len(query_results)} result rows")

            if not query_results:
                return {
                    "success": True,
                    "insights": ["No data found for the given criteria."],
                    "summary": "The query returned no results.",
                    "recommendations": ["Try broadening your search criteria"]
                }

            # Convert to DataFrame for analysis
            df = pd.DataFrame(query_results)

            # Perform statistical analysis
            statistics = self._compute_statistics(df)

            # Detect patterns
            patterns = self._detect_patterns(df)

            # Detect anomalies
            anomalies = self._detect_anomalies(df)

            # Generate insights using LLM
            llm_insights = await self._generate_llm_insights(
                df,
                user_question,
                sql_query,
                statistics,
                patterns,
                anomalies
            )

            # Generate summary
            summary = await self._generate_summary(
                df,
                user_question,
                llm_insights
            )

            # Generate follow-up questions
            follow_ups = await self._generate_follow_ups(
                user_question,
                df,
                llm_insights
            )

            return {
                "success": True,
                "summary": summary,
                "insights": llm_insights,
                "statistics": statistics,
                "patterns": patterns,
                "anomalies": anomalies,
                "follow_up_questions": follow_ups,
                "data_quality": self._assess_data_quality(df)
            }

        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _compute_statistics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Compute basic statistical measures."""
        stats = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": list(df.columns)
        }

        # Numerical columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            stats["numerical_columns"] = {}
            for col in numeric_cols:
                stats["numerical_columns"][col] = {
                    "mean": float(df[col].mean()),
                    "median": float(df[col].median()),
                    "min": float(df[col].min()),
                    "max": float(df[col].max()),
                    "std": float(df[col].std()) if len(df) > 1 else 0,
                    "null_count": int(df[col].isnull().sum())
                }

        # Categorical columns
        categorical_cols = df.select_dtypes(include=['object']).columns
        if len(categorical_cols) > 0:
            stats["categorical_columns"] = {}
            for col in categorical_cols:
                unique_count = df[col].nunique()
                stats["categorical_columns"][col] = {
                    "unique_count": int(unique_count),
                    "null_count": int(df[col].isnull().sum()),
                    "top_values": df[col].value_counts().head(5).to_dict() if unique_count <= 100 else {}
                }

        return stats

    def _detect_patterns(self, df: pd.DataFrame) -> List[str]:
        """Detect interesting patterns in the data."""
        patterns = []

        # Check for time-based patterns
        date_cols = df.select_dtypes(include=['datetime64']).columns
        for col in date_cols:
            # Check for trends
            if len(df) > 2:
                patterns.append(f"Time-based data detected in column: {col}")

        # Check for correlations in numerical data
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) >= 2:
            try:
                corr_matrix = df[numeric_cols].corr()
                # Find strong correlations
                for i in range(len(corr_matrix.columns)):
                    for j in range(i+1, len(corr_matrix.columns)):
                        corr_value = corr_matrix.iloc[i, j]
                        if abs(corr_value) > 0.7:
                            patterns.append(
                                f"Strong correlation ({corr_value:.2f}) between "
                                f"{corr_matrix.columns[i]} and {corr_matrix.columns[j]}"
                            )
            except:
                pass

        # Check for distribution patterns
        for col in numeric_cols:
            if len(df[col]) > 5:
                skewness = df[col].skew()
                if abs(skewness) > 1:
                    direction = "right" if skewness > 0 else "left"
                    patterns.append(f"Skewed distribution in {col} (skewed {direction})")

        return patterns

    def _detect_anomalies(self, df: pd.DataFrame) -> List[str]:
        """Detect anomalies in the data."""
        anomalies = []

        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            if len(df[col]) > 3:
                # Simple outlier detection using IQR
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1

                outliers = df[(df[col] < Q1 - 1.5 * IQR) | (df[col] > Q3 + 1.5 * IQR)]

                if len(outliers) > 0:
                    anomalies.append(
                        f"Found {len(outliers)} outlier(s) in {col} "
                        f"(values outside {Q1 - 1.5 * IQR:.2f} - {Q3 + 1.5 * IQR:.2f})"
                    )

        return anomalies

    async def _generate_llm_insights(
        self,
        df: pd.DataFrame,
        user_question: str,
        sql_query: str,
        statistics: Dict[str, Any],
        patterns: List[str],
        anomalies: List[str]
    ) -> List[str]:
        """Generate insights using LLM."""
        # Prepare data summary for LLM
        data_summary = self._prepare_data_summary(df, statistics)

        prompt = f"""Analyze these query results and generate 3-5 key business insights:

**User Question:** {user_question}

**Data Summary:**
{data_summary}

**Detected Patterns:**
{chr(10).join(patterns) if patterns else "None detected"}

**Anomalies:**
{chr(10).join(anomalies) if anomalies else "None detected"}

Provide 3-5 actionable business insights that answer the user's question. Focus on:
1. Direct answer to the question
2. Notable trends or patterns
3. Surprising findings
4. Business implications
5. Areas of concern or opportunity

Format as bullet points, each starting with "•"."""

        messages = [
            SystemMessage(content="You are a senior data analyst providing business insights."),
            HumanMessage(content=prompt)
        ]

        response = await self.llm.ainvoke(messages)

        # Parse insights
        insights = []
        for line in response.content.split('\n'):
            line = line.strip()
            if line.startswith('•') or line.startswith('-') or line.startswith('*'):
                insights.append(line.lstrip('•-* ').strip())

        return insights if insights else [response.content]

    def _prepare_data_summary(
        self,
        df: pd.DataFrame,
        statistics: Dict[str, Any]
    ) -> str:
        """Prepare concise data summary for LLM."""
        summary_parts = [
            f"Rows: {len(df)}",
            f"Columns: {', '.join(df.columns[:5])}" + ("..." if len(df.columns) > 5 else "")
        ]

        # Add first few rows as examples
        if len(df) > 0:
            summary_parts.append("\nSample data (first 3 rows):")
            for i, row in df.head(3).iterrows():
                row_str = ", ".join([f"{k}: {v}" for k, v in row.items()])
                summary_parts.append(f"  Row {i+1}: {row_str}")

        # Add key statistics
        if "numerical_columns" in statistics:
            summary_parts.append("\nNumerical summaries:")
            for col, stats in list(statistics["numerical_columns"].items())[:3]:
                summary_parts.append(
                    f"  {col}: min={stats['min']:.2f}, max={stats['max']:.2f}, "
                    f"mean={stats['mean']:.2f}, median={stats['median']:.2f}"
                )

        return "\n".join(summary_parts)

    async def _generate_summary(
        self,
        df: pd.DataFrame,
        user_question: str,
        insights: List[str]
    ) -> str:
        """Generate executive summary."""
        prompt = f"""Create a 2-3 sentence executive summary for this analysis:

**Question:** {user_question}

**Key Insights:**
{chr(10).join(['• ' + insight for insight in insights])}

**Data:** {len(df)} records analyzed

Write a clear, concise summary that a business executive would understand."""

        messages = [
            SystemMessage(content="You are a business analyst writing executive summaries."),
            HumanMessage(content=prompt)
        ]

        response = await self.llm.ainvoke(messages)
        return response.content

    async def _generate_follow_ups(
        self,
        user_question: str,
        df: pd.DataFrame,
        insights: List[str]
    ) -> List[str]:
        """Generate relevant follow-up questions."""
        prompt = f"""Based on this analysis, suggest 3 relevant follow-up questions:

**Original Question:** {user_question}

**Key Findings:**
{chr(10).join(['• ' + insight for insight in insights[:3]])}

**Available Data Columns:** {', '.join(df.columns)}

Suggest 3 specific follow-up questions that would provide additional valuable insights.
Format each as a standalone question."""

        messages = [
            SystemMessage(content="You are a data analyst suggesting next steps in analysis."),
            HumanMessage(content=prompt)
        ]

        response = await self.llm.ainvoke(messages)

        # Parse questions
        questions = []
        for line in response.content.split('\n'):
            line = line.strip()
            if line and ('?' in line or line[0].isdigit()):
                # Remove numbering
                clean_line = line.lstrip('0123456789.-) ').strip()
                if clean_line:
                    questions.append(clean_line)

        return questions[:3]

    def _assess_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Assess data quality metrics."""
        total_cells = len(df) * len(df.columns)
        null_cells = df.isnull().sum().sum()

        return {
            "completeness": 1 - (null_cells / total_cells) if total_cells > 0 else 1,
            "null_count": int(null_cells),
            "total_cells": int(total_cells),
            "columns_with_nulls": [col for col in df.columns if df[col].isnull().any()]
        }

    async def compare_results(
        self,
        results_a: List[Dict[str, Any]],
        results_b: List[Dict[str, Any]],
        comparison_context: str
    ) -> Dict[str, Any]:
        """
        Compare two result sets and generate insights.

        Args:
            results_a: First result set
            results_b: Second result set
            comparison_context: Context about what's being compared

        Returns:
            Comparison insights
        """
        try:
            df_a = pd.DataFrame(results_a)
            df_b = pd.DataFrame(results_b)

            prompt = f"""Compare these two datasets:

**Context:** {comparison_context}

**Dataset A:** {len(df_a)} rows
**Dataset B:** {len(df_b)} rows

**Columns:** {', '.join(df_a.columns)}

Provide key differences and insights from this comparison."""

            messages = [
                SystemMessage(content="You are a data analyst performing comparative analysis."),
                HumanMessage(content=prompt)
            ]

            response = await self.llm.ainvoke(messages)

            return {
                "success": True,
                "comparison": response.content,
                "count_a": len(df_a),
                "count_b": len(df_b),
                "difference": len(df_a) - len(df_b)
            }

        except Exception as e:
            logger.error(f"Error comparing results: {e}")
            return {
                "success": False,
                "error": str(e)
            }


# Global instance
insight_agent = None


def get_insight_agent() -> InsightAgent:
    """Get or create insight agent singleton."""
    global insight_agent
    if insight_agent is None:
        insight_agent = InsightAgent()
    return insight_agent

