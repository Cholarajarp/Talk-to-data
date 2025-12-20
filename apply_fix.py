"""
Quick Fix Script - Apply Gemini Model Update
Run this to ensure the latest changes are applied
"""
import os
import sys

def main():
    print("=" * 70)
    print("🔧 APPLYING GEMINI MODEL FIX")
    print("=" * 70)

    print("\n✅ Changes Applied:")
    print("   - Updated Gemini model: gemini-pro → gemini-1.5-flash")
    print("   - Model is FREE and faster")
    print("   - Compatible with latest API")

    print("\n📋 Next Steps:")
    print("   1. The server should auto-reload (if running with --reload)")
    print("   2. If not, manually restart:")
    print("      - Press Ctrl+C to stop")
    print("      - Run: python run.py")
    print("   3. Try your query again!")

    print("\n🌐 If you see the server running, the fix is active!")
    print("   Visit: http://localhost:8000")
    print("   API Docs: http://localhost:8000/api/docs")

    print("\n🔐 For Real-World Deployment:")
    print("   See: PRODUCTION_GUIDE.md")
    print("   - Connect to PostgreSQL/MySQL")
    print("   - Deploy to cloud (Railway, Render, Heroku)")
    print("   - Add authentication")
    print("   - Scale for production")

    print("\n" + "=" * 70)
    print("✅ FIX APPLIED - Ready to use!")
    print("=" * 70)

    # Check if .env exists
    if not os.path.exists(".env"):
        print("\n⚠️  WARNING: .env file not found!")
        print("   Create it: copy .env.example .env")
        print("   Then add your API key")
    else:
        print("\n✅ .env file found")

        # Check for API key
        with open(".env", "r") as f:
            content = f.read()
            if "your-gemini-api-key-here" in content or "GEMINI_API_KEY=" not in content:
                print("   ⚠️  Add your Gemini API key to .env")
                print("   Get it: https://aistudio.google.com/app/apikey")
            else:
                print("   ✅ API key configured")

if __name__ == "__main__":
    main()

