"""
Query API routes - Natural language to SQL conversion and query execution.
Now powered by Agent-Based Architecture with RAG.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from loguru import logger
import time

from database.db_manager import db_manager
from backend.services.visualization_engine import viz_engine
from backend.utils.query_validator import query_validator
from backend.utils.cache_manager import cache_manager
from backend.config import settings

# Agent orchestrator will be lazy-loaded to avoid importing heavy agent
# dependencies at module import time (allows running API without LangChain).
_agent_orchestrator_getter = None
def get_orchestrator():
    """Lazy-load and return the global AgentOrchestrator instance."""
    global _agent_orchestrator_getter
    if _agent_orchestrator_getter is None:
        try:
            from backend.agent_orchestrator import get_orchestrator as _getter
            _agent_orchestrator_getter = _getter
        except Exception as e:
            from loguru import logger
            logger.error(f"Failed to load agent orchestrator: {e}")
            raise HTTPException(status_code=503, detail=f"Agent orchestrator unavailable. Error: {str(e)}")
    return _agent_orchestrator_getter()

# Lazy import LLM service for backward compatibility
llm_service = None

def get_llm_service():
    """Lazy load LLM service."""
    global llm_service
    if llm_service is None:
        try:
            from backend.services.llm_service import llm_service as service
            llm_service = service
        except Exception as e:
            from loguru import logger
            logger.error(f"Failed to load LLM service: {e}")
            raise HTTPException(status_code=503, detail=f"LLM service unavailable. Python 3.11-3.13 recommended. Error: {str(e)}")
    return llm_service

router = APIRouter(prefix="/api", tags=["query"])


class QueryRequest(BaseModel):
    """Request model for natural language query."""
    question: str
    session_id: Optional[str] = None
    use_agent: bool = True  # Enable agent-based processing by default


class ExecuteRequest(BaseModel):
    """Request model for SQL execution."""
    sql: str
    question: Optional[str] = None


@router.post("/query")
async def generate_sql(request: QueryRequest):
    """
    Convert natural language question to SQL query using Enhanced Agent-Based Architecture.

    Features:
    - Schema validation & caching
    - Query optimization hints
    - Column auto-suggestions
    - Multi-step AI planning
    - RAG-powered schema retrieval

    Args:
        request: Question in natural language with optional session_id

    Returns:
        Generated SQL query with explanation, or full analysis if use_agent=True
    """
    logger.info(f"POST /api/query - Question: {request.question} (Agent: {request.use_agent})")

    try:
        # Agent-based processing with ENHANCED FEATURES
        if request.use_agent:
            orchestrator = get_orchestrator()
            
            # Use enhanced planning with validation
            result = await orchestrator.process_query(
                user_question=request.question,
                session_id=request.session_id,
                use_planning=True  # Uses enhanced planner with schema validation
            )

            if not result.get("success"):
                # Enhanced error response with troubleshooting
                return {
                    "success": False,
                    "error": result.get("error", "Agent processing failed"),
                    "error_type": result.get("error_type", "Unknown"),
                    "troubleshooting": result.get("troubleshooting", "Check logs for details"),
                    "sql": "",
                    "explanation": ""
                }

            # Return comprehensive result with advanced features
            return result

        # Legacy processing (backward compatibility)
        else:
            # Get database schema
            schema = db_manager.get_schema()

            if not schema.get("success"):
                raise HTTPException(status_code=500, detail="Failed to retrieve database schema")

            # Generate SQL using LLM (lazy load)
            start_time = time.time()
            service = get_llm_service()
            result = service.generate_sql(request.question, schema)
            generation_time = time.time() - start_time

            if not result.get("success"):
                return {
                    "success": False,
                    "sql": "",
                    "explanation": "",
                    "error": result.get("error", "Failed to generate SQL")
                }

            # Validate generated SQL
            is_valid, error_msg = query_validator.validate(result["sql"])

            if not is_valid:
                logger.warning(f"Generated SQL failed validation: {error_msg}")
                return {
                    "success": False,
                    "sql": result["sql"],
                    "explanation": result["explanation"],
                    "error": f"Generated query failed validation: {error_msg}"
                }

            # Sanitize and add row limit
            sanitized_sql = query_validator.sanitize(result["sql"])
            final_sql = query_validator.add_row_limit(sanitized_sql, settings.max_query_rows)

            logger.info(f"SQL generated successfully in {generation_time:.2f}s")

            return {
                "success": True,
                "sql": final_sql,
                "explanation": result["explanation"],
                "generation_time": round(generation_time, 2),
                "provider": result.get("provider", "unknown")
            }

    except Exception as e:
        logger.error(f"Query generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/execute")
async def execute_query(request: ExecuteRequest):
    """
    Execute SQL query and return results with visualization.

    Args:
        request: SQL query to execute

    Returns:
        Query results with suggested visualization
    """
    logger.info(f"POST /api/execute - SQL: {request.sql[:100]}...")

    try:
        # Validate SQL
        is_valid, error_msg = query_validator.validate(request.sql)

        if not is_valid:
            return {
                "success": False,
                "error": error_msg,
                "data": [],
                "columns": []
            }

        # Sanitize and add row limit
        sanitized_sql = query_validator.sanitize(request.sql)
        final_sql = query_validator.add_row_limit(sanitized_sql, settings.max_query_rows)

        # Check cache if enabled
        if settings.enable_query_cache:
            cached_result = cache_manager.get(final_sql)
            if cached_result:
                logger.info("Returning cached result")
                return {
                    **cached_result,
                    "cached": True
                }

        # Execute query
        start_time = time.time()
        result = db_manager.execute_query(final_sql)
        execution_time = time.time() - start_time

        if not result.get("success"):
            return {
                "success": False,
                "error": result.get("message", "Query execution failed"),
                "data": [],
                "columns": []
            }

        # Analyze results and suggest visualization
        viz_result = viz_engine.analyze_and_suggest(
            result["columns"],
            result["data"],
            result["row_count"]
        )

        # Prepare response
        response = {
            "success": True,
            "columns": result["columns"],
            "data": result["data"],
            "row_count": result["row_count"],
            "execution_time": round(execution_time, 3),
            "chart_type": viz_result.get("chart_type", "table"),
            "chart_config": viz_result.get("chart_config", {}),
            "message": result.get("message", ""),
            "cached": False
        }

        # Cache result if enabled
        if settings.enable_query_cache:
            cache_manager.set(final_sql, response)

        logger.info(f"Query executed successfully in {execution_time:.3f}s")

        return response

    except Exception as e:
        logger.error(f"Query execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/insights")
async def generate_insights(request: ExecuteRequest):
    """
    Generate business insights from query results.

    Args:
        request: SQL query and optional question

    Returns:
        Business insights and summary
    """
    logger.info(f"POST /api/insights - Question: {request.question}")

    try:
        # Execute query first
        sanitized_sql = query_validator.sanitize(request.sql)
        final_sql = query_validator.add_row_limit(sanitized_sql, settings.max_query_rows)

        result = db_manager.execute_query(final_sql)

        if not result.get("success") or result["row_count"] == 0:
            return {
                "success": False,
                "insights": [],
                "summary": "No data available to generate insights.",
                "error": "No query results"
            }

        # Generate insights using LLM
        question = request.question or "Analyze the data"
        insights_result = llm_service.generate_insights(
            question,
            request.sql,
            result
        )

        return insights_result

    except Exception as e:
        logger.error(f"Insight generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ========== NEW AGENT-BASED ENDPOINTS ==========

@router.post("/query/analyze")
async def analyze_with_agents(request: QueryRequest):
    """
    🤖 AGENT-BASED ENDPOINT - Complete analysis workflow.

    This endpoint runs the full multi-agent workflow:
    1. Planner Agent - Analyzes question and creates plan
    2. Schema Agent - Retrieves relevant schema using RAG
    3. SQL Generator Agent - Creates optimized SQL
    4. Executor - Runs validated query
    5. Insight Agent - Analyzes results
    6. Visualization Agent - Creates chart config
    7. Memory Agent - Stores conversation

    Returns comprehensive analysis with SQL, data, insights, and visualization.
    """
    logger.info(f"🤖 POST /api/query/analyze - Question: {request.question}")

    try:
        orchestrator = get_orchestrator()
        result = await orchestrator.process_query(
            user_question=request.question,
            session_id=request.session_id,
            use_planning=True
        )

        return result

    except Exception as e:
        logger.error(f"Agent analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/session/{session_id}/history")
async def get_session_history(session_id: str):
    """
    Get conversation history for a session.

    Args:
        session_id: Session identifier

    Returns:
        List of messages in conversation
    """
    try:
        orchestrator = get_orchestrator()
        history = orchestrator.get_session_history(session_id)

        return {
            "success": True,
            "session_id": session_id,
            "messages": history,
            "message_count": len(history)
        }

    except Exception as e:
        logger.error(f"Failed to get session history: {e}")
        raise HTTPException(status_code=500, detail=str(e))



# @router.delete("/session/{session_id}")
# DEPRECATED: This endpoint has been moved to /backend/routes/session.py
# Use the Session API endpoints from session.py instead
# async def clear_session(session_id: str):
#     """
#     Clear conversation history for a session (backward compatibility).
#
#     Note: This endpoint is deprecated. Use /api/session/{session_id} from session.py instead.
#
#     Args:
#         session_id: Session identifier
#
#     Returns:
#         Success confirmation
#     """
#     # This endpoint has been moved to session.py
#     pass



@router.post("/admin/refresh-embeddings")
async def refresh_schema_embeddings():
    """
    Admin endpoint to refresh schema embeddings from current database.
    Use this after schema changes.

    Returns:
        Success confirmation
    """
    logger.info("POST /api/admin/refresh-embeddings")

    try:
        orchestrator = get_orchestrator()
        result = await orchestrator.refresh_schema_embeddings()

        return result

    except Exception as e:
        logger.error(f"Failed to refresh embeddings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agent/status")
async def get_agent_status():
    """
    Get status of all agents in the system.

    Returns:
        Status information for each agent
    """
    try:
        orchestrator = get_orchestrator()

        return {
            "success": True,
            "agents": {
                "planner": {"status": "active", "description": "Plans and coordinates workflow"},
                "schema": {"status": "active", "description": "RAG-powered schema retrieval"},
                "sql_generator": {"status": "active", "description": "Generates safe SQL queries"},
                "insight": {"status": "active", "description": "Analyzes data and generates insights"},
                "visualization": {"status": "active", "description": "Creates chart configurations"},
                "memory": {"status": "active", "description": "Manages conversation history"}
            },
            "tools": {
                "schema_search": {"status": "active"},
                "sql_execute": {"status": "active"},
                "sql_validate": {"status": "active"},
                "chart_generate": {"status": "active"}
            },
            "rag": {
                "vector_store": "FAISS",
                "embedding_model": "all-MiniLM-L6-v2"
            }
        }

    except Exception as e:
        logger.error(f"Failed to get agent status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


