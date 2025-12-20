"""
Agent Orchestrator - Main coordinator for multi-agent workflow.

This is the brain of the system that:
1. Receives user questions
2. Coordinates all specialized agents
3. Executes the complete analysis workflow
4. Returns comprehensive results
"""
from typing import Dict, Any, List, Optional
from loguru import logger
import asyncio
import time

from agents.planner_agent import get_planner_agent
from agents.schema_agent import get_schema_agent
from agents.sql_agent import get_sql_generator_agent
from agents.insight_agent import get_insight_agent
from agents.viz_agent import get_viz_agent
from agents.memory_agent import get_memory_agent

from tools.schema_tool import get_schema_tools
from tools.sql_executor import get_sql_tools
from tools.chart_tool import get_chart_tools

from database.db_manager import db_manager


class AgentOrchestrator:
    """
    Main orchestrator that coordinates all agents to answer user questions.

    This class implements the complete agentic workflow:
    1. Planner analyzes question
    2. Schema Agent retrieves relevant schema (RAG)
    3. SQL Generator creates query
    4. Query is executed
    5. Insight Agent analyzes results
    6. Visualization Agent creates charts
    7. Memory Agent stores conversation
    """

    def __init__(self):
        """Initialize orchestrator and all agents."""
        logger.info("Initializing Agent Orchestrator with Advanced Features...")

        # Initialize all agents
        self.schema_agent = get_schema_agent()
        self.sql_agent = get_sql_generator_agent()
        self.insight_agent = get_insight_agent()
        self.viz_agent = get_viz_agent()
        self.memory_agent = get_memory_agent()

        # Initialize tools for planner
        all_tools = []
        all_tools.extend(get_schema_tools())
        all_tools.extend(get_sql_tools())
        all_tools.extend(get_chart_tools())

        # Initialize planner with tools and enhanced features
        self.planner_agent = get_planner_agent(tools=all_tools)
        
        # Load schema for validation and optimization
        schema = db_manager.get_schema()
        if schema.get("success"):
            self.planner_agent.load_schema(schema)
            logger.info("✓ Planner loaded with schema validation & optimization")

        logger.info("✓ Agent Orchestrator initialized with all advanced features")

    async def process_query(
        self,
        user_question: str,
        session_id: Optional[str] = None,
        use_planning: bool = True
    ) -> Dict[str, Any]:
        """
        Process user question through complete agentic workflow.

        Args:
            user_question: Natural language question from user
            session_id: Optional session ID for conversation memory
            use_planning: Whether to use planner agent (True) or direct execution (False)

        Returns:
            Complete analysis result with SQL, data, insights, and visualization
        """
        start_time = time.time()

        try:
            logger.info(f"Processing query: {user_question}")

            # Create or get session
            if not session_id:
                session_id = self.memory_agent.create_session()

            # Add user message to memory
            self.memory_agent.add_message(session_id, "user", user_question)

            # Get conversation context
            context = self.memory_agent.get_relevant_context(session_id, user_question)

            # Execute workflow
            if use_planning:
                result = await self._execute_with_planner(
                    user_question,
                    session_id,
                    context
                )
            else:
                result = await self._execute_direct(
                    user_question,
                    session_id,
                    context
                )

            # Add execution time
            result["execution_time"] = time.time() - start_time
            result["session_id"] = session_id

            # Store in memory
            if result.get("success"):
                self.memory_agent.add_message(
                    session_id,
                    "assistant",
                    result.get("summary", "Analysis completed"),
                    metadata={
                        "sql": result.get("sql"),
                        "insights": result.get("insights"),
                        "chart_type": result.get("chart", {}).get("type")
                    }
                )

                # Store last query for follow-ups
                if result.get("sql") and result.get("data"):
                    self.memory_agent.set_last_query(
                        session_id,
                        user_question,
                        result.get("sql"),
                        result.get("data")
                    )

            logger.info(f"Query processed in {result.get('execution_time', 0):.2f}s")
            return result

        except KeyError as ke:
            logger.error(f"KeyError processing query: {ke}, Key: {ke.args}", exc_info=True)
            return {
                "success": False,
                "error": f"Internal error accessing key: {ke.args[0] if ke.args else 'unknown'}",
                "error_type": "KeyError",
                "execution_time": time.time() - start_time,
                "session_id": session_id,
                "troubleshooting": "This may indicate a configuration or data structure issue. Check logs."
            }
        except Exception as e:
            logger.error(f"Error processing query: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e) if str(e) else f"{type(e).__name__} occurred",
                "error_type": type(e).__name__,
                "execution_time": time.time() - start_time,
                "session_id": session_id,
                "troubleshooting": "Check logs for full error details"
            }

    async def _execute_with_planner(
        self,
        user_question: str,
        session_id: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute query using planner agent to coordinate workflow."""
        logger.info("Executing with planner agent coordination")

        # Step 1: Planner analyzes and creates plan
        plan_result = await self.planner_agent.plan_query(
            user_question,
            chat_history=context.get("recent_messages", [])
        )
        
        logger.info(f"Plan result success: {plan_result.get('success')}, keys: {list(plan_result.keys())}")

        if not plan_result.get("success"):
            error_msg = plan_result.get('error', 'Unknown planning error')
            return {
                "success": False,
                "error": f"Planning failed: {error_msg}",
                "error_type": plan_result.get('error_type', 'PlanningError'),
                "troubleshooting": plan_result.get('troubleshooting', 'Check logs for details')
            }

        # Execute the standard workflow (planner provides context)
        return await self._execute_direct(
            user_question,
            session_id,
            context,
            plan_context=plan_result.get("plan")
        )

    async def _execute_direct(
        self,
        user_question: str,
        session_id: str,
        context: Dict[str, Any],
        plan_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute query through direct agent coordination.

        This is the core workflow:
        1. Schema retrieval (RAG)
        2. SQL generation
        3. Query execution
        4. Insight generation
        5. Visualization generation
        """

        # Step 1: Retrieve relevant schema using RAG
        logger.info("Step 1: Retrieving schema with RAG")
        schema_result = await self.schema_agent.retrieve_schema(
            user_question,
            top_k=5
        )

        if not schema_result.get("success"):
            error_msg = schema_result.get('error', 'Unknown schema error')
            return {
                "success": False,
                "error": f"Schema retrieval failed: {error_msg}",
                "step": "schema_retrieval",
                "troubleshooting": "Check if database schema is initialized and RAG embeddings are created"
            }

        # Step 2: Generate SQL query
        logger.info("Step 2: Generating SQL query")
        sql_result = await self.sql_agent.generate_sql(
            user_question,
            schema_result,
            plan_context
        )

        if not sql_result.get("success"):
            error_msg = sql_result.get('error', 'Unknown SQL generation error')
            validation_errors = sql_result.get('validation_errors', [])
            return {
                "success": False,
                "error": f"SQL generation failed: {error_msg}",
                "validation_errors": validation_errors,
                "step": "sql_generation",
                "schema_context": schema_result,
                "troubleshooting": "Check if the question references valid tables and columns"
            }

        sql_query = sql_result["sql"]

        # Step 3: Execute SQL query
        logger.info("Step 3: Executing SQL query")
        execution_result = db_manager.execute_query(sql_query)

        if not execution_result.get("success"):
            error_msg = execution_result.get('error', 'Unknown execution error')
            return {
                "success": False,
                "error": f"Query execution failed: {error_msg}",
                "step": "execution",
                "sql": sql_query,
                "schema_context": schema_result,
                "troubleshooting": "Check if SQL syntax is correct and tables exist"
            }

        query_data = execution_result.get("data", [])

        # Step 4: Generate insights
        logger.info("Step 4: Generating insights")
        insight_result = await self.insight_agent.generate_insights(
            query_data,
            user_question,
            sql_query,
            metadata=execution_result
        )

        # Step 5: Generate visualization
        logger.info("Step 5: Generating visualization")
        viz_result = await self.viz_agent.recommend_visualization(
            query_data,
            user_question,
            sql_query
        )

        # Compile complete result
        result = {
            "success": True,
            "question": user_question,
            "sql": sql_query,
            "sql_explanation": sql_result.get("explanation", ""),
            "data": query_data,
            "row_count": len(query_data),
            "columns": execution_result.get("columns", []),
            "insights": insight_result.get("insights", []) if insight_result else [],
            "summary": insight_result.get("summary", "") if insight_result else "",
            "statistics": insight_result.get("statistics", {}) if insight_result else {},
            "patterns": insight_result.get("patterns", []) if insight_result else [],
            "anomalies": insight_result.get("anomalies", []) if insight_result else [],
            "follow_up_questions": insight_result.get("follow_up_questions", []) if insight_result else [],
            "chart": {
                "type": viz_result.get("chart_type", "bar") if viz_result else "bar",
                "config": viz_result.get("config", {}) if viz_result else {},
                "reasoning": viz_result.get("reasoning", "") if viz_result else ""
            },
            "schema_context": {
                "relevant_tables": schema_result.get("relevant_tables", []),
                "context": schema_result.get("context", "")
            },
            "metadata": {
                "execution_time_ms": execution_result.get("execution_time", 0) * 1000,
                "query_complexity": sql_result.get("complexity", "unknown"),
                "data_quality": insight_result.get("data_quality", {}),
                "plan_used": plan_context is not None
            }
        }

        return result

    async def explain_query(
        self,
        sql_query: str
    ) -> Dict[str, Any]:
        """
        Explain a SQL query in plain English.

        Args:
            sql_query: SQL query to explain

        Returns:
            Explanation result
        """
        try:
            explanation = await self.sql_agent.explain_sql(sql_query)

            return {
                "success": True,
                "sql": sql_query,
                "explanation": explanation
            }
        except Exception as e:
            logger.error(f"Error explaining query: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def optimize_query(
        self,
        sql_query: str
    ) -> Dict[str, Any]:
        """
        Get optimization suggestions for a SQL query.

        Args:
            sql_query: SQL query to optimize

        Returns:
            Optimization suggestions
        """
        try:
            # Get schema context
            schema = db_manager.get_schema()

            # Get optimization suggestions
            result = await self.sql_agent.optimize_sql(sql_query, {"schema": schema.get("tables", {})})

            return result
        except Exception as e:
            logger.error(f"Error optimizing query: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def compare_queries(
        self,
        query_a: str,
        query_b: str,
        comparison_context: str
    ) -> Dict[str, Any]:
        """
        Compare results of two queries.

        Args:
            query_a: First SQL query
            query_b: Second SQL query
            comparison_context: Context about what's being compared

        Returns:
            Comparison result
        """
        try:
            # Execute both queries
            result_a = db_manager.execute_query(query_a)
            result_b = db_manager.execute_query(query_b)

            if not result_a.get("success"):
                return {
                    "success": False,
                    "error": f"Query A failed: {result_a.get('error')}"
                }

            if not result_b.get("success"):
                return {
                    "success": False,
                    "error": f"Query B failed: {result_b.get('error')}"
                }

            # Compare results
            comparison = await self.insight_agent.compare_results(
                result_a.get("data", []),
                result_b.get("data", []),
                comparison_context
            )

            return {
                "success": True,
                "query_a": query_a,
                "query_b": query_b,
                "results_a": result_a.get("data", []),
                "results_b": result_b.get("data", []),
                "comparison": comparison
            }

        except Exception as e:
            logger.error(f"Error comparing queries: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def get_session_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get conversation history for a session."""
        return self.memory_agent.get_conversation_history(session_id)

    def clear_session(self, session_id: str):
        """Clear session history."""
        self.memory_agent.clear_session(session_id)

    async def refresh_schema_embeddings(self):
        """Refresh schema embeddings from current database."""
        try:
            self.schema_agent.refresh_embeddings()
            return {
                "success": True,
                "message": "Schema embeddings refreshed successfully"
            }
        except Exception as e:
            logger.error(f"Error refreshing embeddings: {e}")
            return {
                "success": False,
                "error": str(e)
            }


# Global orchestrator instance
_orchestrator = None


def get_orchestrator() -> AgentOrchestrator:
    """Get or create global orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator

