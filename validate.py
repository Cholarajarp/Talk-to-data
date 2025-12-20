"""
Validate installation and configuration
"""
import sys
import os

print("=" * 60)
print("🔍 Talk to Data - Installation Validator")
print("=" * 60)

# Check Python version
print(f"\n✓ Python version: {sys.version}")

# Check required packages
required_packages = [
    'fastapi',
    'uvicorn',
    'sqlalchemy',
    'openai',
    'anthropic',
    'pandas',
    'pydantic',
    'loguru'
]

print("\n📦 Checking required packages...")
missing_packages = []
for package in required_packages:
    try:
        __import__(package)
        print(f"  ✓ {package}")
    except ImportError:
        print(f"  ✗ {package} - MISSING")
        missing_packages.append(package)

if missing_packages:
    print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)

# Check configuration
print("\n⚙️  Checking configuration...")
try:
    from backend.config import settings
    print(f"  ✓ Database type: {settings.database_type}")
    print(f"  ✓ API host: {settings.api_host}:{settings.api_port}")
    print(f"  ✓ LLM provider: {settings.llm_provider}")

    if settings.openai_api_key:
        print(f"  ✓ OpenAI API key: configured ({len(settings.openai_api_key)} chars)")
    elif settings.anthropic_api_key:
        print(f"  ✓ Anthropic API key: configured ({len(settings.anthropic_api_key)} chars)")
    elif settings.gemini_api_key:
        print(f"  ✓ Gemini API key: configured ({len(settings.gemini_api_key)} chars)")
    else:
        print("  ⚠️  No API key configured - SQL generation will not work")
        print("     Add OPENAI_API_KEY, ANTHROPIC_API_KEY, or GEMINI_API_KEY to .env file")

except Exception as e:
    print(f"  ✗ Configuration error: {e}")
    sys.exit(1)

# Check database
print("\n💾 Checking database...")
try:
    from database.db_manager import db_manager
    schema = db_manager.get_schema()
    if schema.get("success"):
        print(f"  ✓ Database accessible")
        print(f"  ✓ Tables found: {schema.get('table_count', 0)}")
        if schema.get('table_count', 0) == 0:
            print("  ⚠️  No tables found - database will be initialized on first run")
    else:
        print(f"  ⚠️  Database warning: {schema.get('message', 'Unknown')}")
except Exception as e:
    print(f"  ⚠️  Database check failed: {e}")
    print("     Database will be initialized on first run")

print("\n" + "=" * 60)
print("✅ Validation complete!")
print("\nReady to run: python run.py")
print("=" * 60)

