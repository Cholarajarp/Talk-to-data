import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import sys
import os

# Add parent directory to path to allow imports from backend
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app

@pytest.fixture(scope="session", autouse=True)
def mock_llms():
    """Mock LLM classes to avoid API key validation and external calls."""
    with patch("langchain_google_genai.ChatGoogleGenerativeAI") as mock_gemini, \
         patch("langchain_openai.ChatOpenAI") as mock_openai, \
         patch("langchain_anthropic.ChatAnthropic") as mock_anthropic:

        # Configure mocks to return another mock instance
        mock_instance = MagicMock()
        mock_instance.invoke.return_value = MagicMock(content="SELECT * FROM customers LIMIT 10")
        mock_instance.ainvoke.return_value = MagicMock(content="SELECT * FROM customers LIMIT 10")

        mock_gemini.return_value = mock_instance
        mock_openai.return_value = mock_instance
        mock_anthropic.return_value = mock_instance

        yield

@pytest.fixture(scope="module")
def client():
    """Create a TestClient instance that triggers the lifespan events."""
    # We use the context manager to ensure startup/shutdown events run
    with TestClient(app) as c:
        yield c
