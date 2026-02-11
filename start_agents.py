"""
Quick Start Script for Talk to Data - Agent-Based SQL Analyst

This script:
1. Checks dependencies
2. Initializes database
3. Creates schema embeddings
4. Starts the server
"""
import sys
import os
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    print(f"✓ Python version: {version.major}.{version.minor}.{version.micro}")

    if version < (3, 11):
        print("⚠️  Warning: Python 3.11+ recommended for best compatibility")
    elif version.major == 3 and version.minor == 14:
        print("⚠️  Warning: Python 3.14 may have compatibility issues with some dependencies")
        print("   Recommended: Python 3.11, 3.12, or 3.13")
    else:
        print("✓ Python version compatible")

    return True

def check_env_file():
    """Check if .env file exists."""
    env_path = Path(".env")
    if env_path.exists():
        print("✓ .env file found")
        return True
    else:
        print("⚠️  .env file not found")
        print("\nCreating .env from .env.example...")

        example_path = Path(".env.example")
        if example_path.exists():
            import shutil
            shutil.copy(".env.example", ".env")
            print("✓ Created .env file")
            print("\n⚠️  IMPORTANT: Edit .env and add your LLM API key!")
            print("   Supported providers: OpenAI, Anthropic, Gemini")
            return False
        else:
            print("❌ .env.example not found. Please create .env manually.")
            return False

def check_dependencies():
    """Check if required packages are installed."""
    print("\nChecking dependencies...")

    required = [
        ("fastapi", "fastapi"),
        ("langchain", "langchain"),
        ("faiss-cpu", "faiss"),
        ("sentence-transformers", "sentence_transformers"),
        ("sqlalchemy", "sqlalchemy"),
        ("pandas", "pandas")
    ]

    missing = []
    for package, module in required:
        try:
            __import__(module)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ❌ {package} (module: {module}) - MISSING")
            missing.append(package)

    if missing:
        print(f"\n⚠️  Missing packages: {', '.join(missing)}")
        print("   Run: pip install -r requirements.txt")
        return False

    print("✓ All dependencies installed")
    return True

def check_database():
    """Check if database exists and is initialized."""
    db_path = Path("database/analytics.db")

    if db_path.exists():
        print("✓ Database found")
        return True
    else:
        print("⚠️  Database not found, will be created on first run")
        return True

def create_directories():
    """Create required directories."""
    dirs = [
        "data/vector_store",
        "data/memory",
        "logs"
    ]

    for dir_path in dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)

    print("✓ Required directories created")
    return True

def main():
    """Main startup script."""
    print("=" * 60)
    print("🤖 Talk to Data - Agent-Based SQL Analyst")
    print("=" * 60)
    print("\nStartup checks...\n")

    # Run checks
    checks = [
        ("Python Version", check_python_version),
        ("Environment File", check_env_file),
        ("Dependencies", check_dependencies),
        ("Database", check_database),
        ("Directories", create_directories)
    ]

    all_passed = True
    for name, check_func in checks:
        try:
            result = check_func()
            if not result:
                all_passed = False
        except Exception as e:
            print(f"❌ {name} check failed: {e}")
            all_passed = False
        print()

    print("=" * 60)

    if not all_passed:
        print("\n⚠️  Some checks failed. Please fix issues before starting.")
        print("\nSetup steps:")
        print("1. pip install -r requirements.txt")
        print("2. Copy .env.example to .env")
        print("3. Add your LLM API key to .env")
        print("4. Run this script again")
        sys.exit(1)

    print("✓ All checks passed!")
    print("\n" + "=" * 60)
    print("Starting server...")
    print("=" * 60)
    print("\nAccess the application at:")
    print("  → http://localhost:8000")
    print("  → API Docs: http://localhost:8000/api/docs")
    print("\nAgent Status Endpoint:")
    print("  → http://localhost:8000/api/agent/status")
    print("\n" + "=" * 60)
    print("\nPress Ctrl+C to stop the server\n")

    # Start the server
    try:
        import uvicorn
        uvicorn.run(
            "backend.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped")
    except Exception as e:
        print(f"\n❌ Server failed to start: {e}")
        print("\nTry running manually:")
        print("  python -m uvicorn backend.main:app --reload")
        sys.exit(1)

if __name__ == "__main__":
    main()

