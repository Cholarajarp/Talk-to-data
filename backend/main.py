"""
Talk to Data - SQL Data Analyst Assistant
Main FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from loguru import logger
import sys
import os

from backend.config import settings
from backend.routes import schema, query
from backend.middleware.error_handler import setup_exception_handlers
from database.db_manager import db_manager
from backend.utils.monitoring import setup_logging, performance_monitor

# Configure logging
setup_logging()


# Create FastAPI app
app = FastAPI(
    title="Talk to Data - SQL Data Analyst Assistant",
    description="Natural language to SQL query converter with AI-powered insights",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("=" * 60)
    logger.info("Starting Talk to Data - SQL Data Analyst Assistant")
    logger.info("=" * 60)
    # logger.info("Startup logic temporarily disabled for debugging.")
    # return

    # Initialize database
    try:
        # Check if schema exists
        if not db_manager.table_exists("customers"):
            logger.info("Initializing database schema...")
            db_manager.initialize_schema("database/schema.sql")

            # Seed data
            logger.info("Seeding database with sample data...")
            from database.seed_data import seed_database
            seed_database()

            logger.info("Database initialization completed!")
        else:
            logger.info("Database already initialized")

        # Verify schema
        schema_info = db_manager.get_schema()
        logger.info(f"Database ready with {schema_info.get('table_count', 0)} tables")

    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        logger.warning("Application will start but database queries may fail")

    # Initialize advanced features
    try:
        logger.info("\n🚀 Initializing Advanced Features...")
        
        # 1. Initialize schema cache
        from backend.utils.schema_cache import get_schema_cache
        cache = get_schema_cache()
        schema = db_manager.get_schema()
        if schema.get("success"):
            cache.set_schema(schema)
            logger.info("✓ Schema cache initialized")
        
        # 2. Initialize agents with schema
        from agents.planner_agent import get_planner_agent
        from agents.schema_agent import get_schema_agent
        
        planner = get_planner_agent()
        if schema.get("success"):
            planner.load_schema(schema)
            logger.info("✓ Planner agent initialized with schema validation")
        
        schema_agent = get_schema_agent()
        logger.info("✓ Schema agent initialized with RAG")
        
        # 3. Initialize agent orchestrator
        from backend.agent_orchestrator import AgentOrchestrator
        app.state.orchestrator = AgentOrchestrator()
        logger.info("✓ Agent orchestrator initialized")
        
        logger.info("\n🎉 All advanced features activated!")
        logger.info("   - Schema caching & validation")
        logger.info("   - Query optimization hints")
        logger.info("   - Column auto-suggestions")
        logger.info("   - Enhanced error handling")
        logger.info("   - Multi-step AI planning")
        
    except Exception as e:
        logger.error(f"Advanced features initialization failed: {e}")
        logger.warning("Application will run with basic features only")

    logger.info(f"\n📚 API Documentation: http://{settings.api_host}:{settings.api_port}/api/docs")
    logger.info(f"🌐 Application URL: http://{settings.api_host}:{settings.api_port}/")
    logger.info(f"🤖 LLM Provider: {settings.llm_provider} ({settings.gemini_model if settings.llm_provider == 'gemini' else 'N/A'})")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown."""
    logger.info("Shutting down Talk to Data...")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup exception handlers
setup_exception_handlers(app)

# Include routers
app.include_router(schema.router)
app.include_router(query.router)

# Import and include export router
from backend.routes import export
app.include_router(export.router)

# Import and include session router
from backend.routes import session
app.include_router(session.router)

# Add rate limiting middleware
from backend.middleware.auth import rate_limit_middleware
app.middleware("http")(rate_limit_middleware)

# Mount static files
if os.path.exists("frontend/static"):
    app.mount("/static", StaticFiles(directory="frontend/static"), name="static")


@app.get("/")
async def root():
    """Serve the main frontend application."""
    if os.path.exists("frontend/index.html"):
        return FileResponse("frontend/index.html")
    return {"message": "Talk to Data API is running. Visit /api/docs for documentation."}


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Talk to Data",
        "version": "1.0.0"
    }


@app.get("/api/metrics")
async def get_metrics():
    """Get application performance metrics."""
    return {
        "success": True,
        "metrics": performance_monitor.get_metrics()
    }








if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.reload,
        log_level=settings.log_level.lower()
    )

