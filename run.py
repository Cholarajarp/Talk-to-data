import os
import sys
import warnings

# Suppress warnings
warnings.filterwarnings("ignore", message=".*Core Pydantic V1 functionality.*")
warnings.filterwarnings("ignore", message=".*_UnionGenericAlias.*")
warnings.filterwarnings("ignore", message=".*AiohttpClientSession.*")
warnings.filterwarnings("ignore", message=".*SwigPy.*")
warnings.filterwarnings("ignore", message=".*swigvarlink.*")

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    print("=" * 60)
    print("🚀 Talk to Data - SQL Data Analyst Assistant")
    print("=" * 60)
    
    # Check Python version
    import sys
    py_version = sys.version_info
    if py_version >= (3, 14):
        print(f"\n⚠️  WARNING: Python {py_version.major}.{py_version.minor} detected!")
        print("This application may have compatibility issues with Python 3.14+")
        print("Recommended: Python 3.11, 3.12, or 3.13")
        print("\nContinuing anyway...")
        # Removed sys.exit(1) to allow running on Python 3.14

    # Check for API key
    from backend.config import settings

    if not settings.openai_api_key and not settings.anthropic_api_key and not settings.gemini_api_key:
        print("\n⚠️  WARNING: No LLM API key configured!")
        print("Please add your API key to .env file:")
        print("  - OPENAI_API_KEY=sk-your-key-here")
        print("  OR")
        print("  - ANTHROPIC_API_KEY=sk-ant-your-key-here")
        print("  OR")
        print("  - GEMINI_API_KEY=your-gemini-key-here")
        print("\nThe app will start but SQL generation will fail without an API key.")
        print("\nPress Enter to continue anyway, or Ctrl+C to exit...")
        try:
            input()
        except KeyboardInterrupt:
            print("\n\nExiting...")
            sys.exit(0)

    # Start the server
    print("\n📦 Starting FastAPI server...")
    print(f"🌐 Application URL: http://{settings.api_host}:{settings.api_port}")
    print(f"📚 API Docs: http://{settings.api_host}:{settings.api_port}/api/docs")
    print("\n⌨️  Press Ctrl+C to stop the server\n")
    print("=" * 60)

    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.reload,
        log_level=settings.log_level.lower()
    )

if __name__ == "__main__":
    main()

