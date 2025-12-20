"""
Demo Script - Interactive Agent-Based SQL Analyst

Run this script to see the agent system in action with sample questions.
"""
import asyncio
import json
from loguru import logger

# Configure simple logging for demo
logger.remove()
logger.add(lambda msg: print(msg, end=''), format="{message}", level="INFO")

def _print_header(title):
    """Print a formatted header."""
    print("="*70)
    print(title)
    print("="*70)

def _print_section(title, content):
    """Print a formatted section with title."""
    print("-" * 70)
    print(title)
    print("-" * 70)
    print(content)
    print()

def _print_questions(questions):
    """Print demo questions."""
    _print_header("DEMO QUESTIONS")
    for i, q in enumerate(questions, 1):
        print(f"{i}. {q}")

def _print_workflow_steps():
    """Print agent workflow steps."""
    print("🤖 Agent Workflow:")
    steps = [
        "1. Planner Agent → Analyzing question...",
        "2. Schema Agent → Retrieving relevant tables (RAG)...",
        "3. SQL Generator → Creating optimized query...",
        "4. Executor → Running validated SQL...",
        "5. Insight Agent → Analyzing results...",
        "6. Visualization Agent → Creating chart config...",
        "7. Memory Agent → Storing conversation...\n"
    ]
    for step in steps:
        print(f"  {step}")

def _display_results(result):
    """Display query results and analysis."""
    print("✅ ANALYSIS COMPLETE\n")
    
    _print_section("📝 GENERATED SQL:", result.get('sql', 'N/A'))
    
    if result.get('sql_explanation'):
        _print_section("💡 SQL EXPLANATION:", result['sql_explanation'])
    
    _display_data_preview(result.get('data', []))
    _display_section_if_exists("💡 KEY INSIGHTS:", result.get('insights', []))
    _display_section_if_exists("📋 EXECUTIVE SUMMARY:", [result.get('summary', '')])
    _display_chart(result.get('chart', {}))
    _display_section_if_exists("❓ SUGGESTED FOLLOW-UP QUESTIONS:", result.get('follow_up_questions', []))
    _display_metrics(result)
    _display_session_info(result)
    _print_success_summary()

def _display_data_preview(data):
    """Display data results preview."""
    print("-" * 70)
    print("📊 RESULTS PREVIEW:")
    print("-" * 70)
    print(f"Returned {len(data)} rows")
    if data:
        print("\nFirst 3 rows:")
        for i, row in enumerate(data[:3], 1):
            print(f"  {i}. {json.dumps(row, indent=4)}")
    print()

def _display_section_if_exists(title, items):
    """Display a section if items exist."""
    if items and items[0]:
        print("-" * 70)
        print(title)
        print("-" * 70)
        for i, item in enumerate(items, 1):
            print(f"  {i}. {item}")
        print()

def _display_chart(chart):
    """Display chart recommendation."""
    if chart:
        print("-" * 70)
        print("📈 VISUALIZATION:")
        print("-" * 70)
        print(f"  Chart Type: {chart.get('type', 'N/A')}")
        print(f"  Reasoning: {chart.get('reasoning', 'N/A')}")
        print()

def _display_metrics(result):
    """Display performance metrics."""
    print("-" * 70)
    print("⚡ PERFORMANCE METRICS:")
    print("-" * 70)
    print(f"  Total execution time: {result.get('execution_time', 0):.2f}s")
    print(f"  Query complexity: {result.get('metadata', {}).get('query_complexity', 'N/A')}")
    print()

def _display_session_info(result):
    """Display session information."""
    print("-" * 70)
    print("💾 SESSION INFO:")
    print("-" * 70)
    print(f"  Session ID: {result.get('session_id', 'N/A')}")
    print(f"  Conversation context preserved for follow-ups")
    print()

def _print_success_summary():
    """Print success summary."""
    _print_header("✅ DEMO COMPLETED SUCCESSFULLY")
    print("\nThe agent system:")
    print("  ✓ Understood your question semantically")
    print("  ✓ Retrieved relevant schema using RAG")
    print("  ✓ Generated safe, optimized SQL")
    print("  ✓ Analyzed results for insights")
    print("  ✓ Recommended appropriate visualization")
    print("  ✓ Stored conversation for follow-ups")
    print("\n🚀 Ready for production use!")

def _print_error_message(error_msg):
    """Print query error message."""
    print(f"❌ Query failed: {error_msg}")
    print("\nThis might be due to:")
    print("  - Missing LLM API key in .env")
    print("  - Database not initialized")
    print("  - Missing dependencies")
    print("\nRun: python test_agents.py  to diagnose issues")

def _print_import_error(error):
    """Print import error message."""
    print(f"\n❌ Import Error: {error}")
    print("\nMissing dependencies. Install with:")
    print("  pip install -r requirements.txt")

def _print_exception_error(error):
    """Print generic exception error."""
    print(f"\n❌ Error: {error}")
    import traceback
    traceback.print_exc()
    print("\nTroubleshooting:")
    print("  1. Ensure .env file exists with LLM API key")
    print("  2. Run: python test_agents.py")
    print("  3. Check logs for detailed errors")

async def demo_agent_workflow():
    """Demonstrate the complete agent workflow."""

    print("\n" + "="*70)
    print("🤖 TALK TO DATA - AGENT-BASED SQL ANALYST DEMO")
    print("="*70)

    try:
        from backend.agent_orchestrator import get_orchestrator

        print("\n✓ Initializing agent system...")
        orchestrator = get_orchestrator()
        print("✓ All agents loaded successfully\n")

        questions = [
            "Show me the top 5 customers by total revenue",
            "What are the sales trends by month?",
            "Which product categories are most profitable?"
        ]

        _print_questions(questions)
        print("\n" + "="*70)
        print("PROCESSING FIRST QUESTION")
        print("="*70)

        question = questions[0]
        print(f"\n💬 Question: {question}\n")
        _print_workflow_steps()

        result = await orchestrator.process_query(
            user_question=question,
            use_planning=True
        )

        if result.get("success"):
            _display_results(result)
        else:
            _print_error_message(result.get('error'))

    except ImportError as e:
        _print_import_error(e)
    except Exception as e:
        _print_exception_error(e)

def main():
    """Run the demo."""
    try:
        asyncio.run(demo_agent_workflow())
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")

if __name__ == "__main__":
    main()

