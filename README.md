# 🚀 Talk to Data - Agent-Based SQL Analyst

**Transform natural language into SQL insights using multi-agent AI architecture powered by LangChain & RAG.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-green.svg)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-0.3.0-orange.svg)](https://langchain.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 📋 Overview

**Talk to Data** is a production-ready, **agent-based** SQL data analyst that thinks, plans, and analyzes data like a real analyst. Built with LangChain agents, RAG (Retrieval-Augmented Generation), and multi-LLM support, it goes beyond simple query generation to provide comprehensive data analysis.

### 🤖 Agent-Based Architecture (NEW!)

This system uses **7 specialized AI agents** that work together:

1. **Planner Agent** - Orchestrates workflow and breaks down complex questions
2. **Schema Agent** - Retrieves relevant schema using RAG (vector search)
3. **SQL Generator Agent** - Creates safe, optimized SQL queries
4. **Insight Agent** - Analyzes results and detects trends/patterns
5. **Visualization Agent** - Recommends optimal chart types
6. **Memory Agent** - Manages conversation context for follow-ups
7. **Executor Tool** - Safely executes validated queries

**➡️ [Read Complete Agent Documentation](README_AGENTS.md)**

### ✨ Key Features

- 🤖 **Multi-Agent System**: LangChain agents with specialized roles
- 🔍 **RAG-Powered Schema Search**: Semantic search with FAISS/ChromaDB
- 💬 **Conversation Memory**: Context-aware follow-up questions
- 🎯 **Intelligent Planning**: Multi-step query orchestration
- 📊 **Smart Visualizations**: Context-aware chart generation
- 🔐 **Production-Ready**: Rate limiting, authentication, monitoring
- 🐳 **Docker Support**: Easy containerized deployment
- 📈 **Business Insights**: AI-generated trend analysis
- 💾 **Data Export**: Export to CSV, JSON, or Excel
- 🛡️ **SQL Safety**: Read-only enforcement, automatic validation

---

## 🏗️ Architecture

### Agent-Based Structure

```
talk-to-data/
├── agents/                      # 🤖 AGENT MODULES (NEW)
│   ├── planner_agent.py        # Workflow orchestration
│   ├── schema_agent.py         # RAG-powered schema retrieval
│   ├── sql_agent.py            # SQL generation & validation
│   ├── insight_agent.py        # Data analysis & insights
│   ├── viz_agent.py            # Visualization recommendations
│   └── memory_agent.py         # Conversation memory
├── tools/                       # 🛠️ LANGCHAIN TOOLS (NEW)
│   ├── schema_tool.py          # Schema search tools
│   ├── sql_executor.py         # SQL execution tools
│   └── chart_tool.py           # Chart generation tools
├── rag/                         # 🔍 RAG COMPONENTS (NEW)
│   ├── schema_embeddings.py    # Vector embeddings
│   └── vector_store.py         # FAISS/ChromaDB
├── backend/
│   ├── agent_orchestrator.py  # Main agent coordinator (NEW)
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration
│   ├── routes/                 # API endpoints
│   ├── services/               # LLM service, visualization
│   └── utils/                  # Validation, caching, monitoring
├── database/
│   ├── db_manager.py           # Database operations
│   ├── schema.sql              # Schema definition
│   └── seed_data.py            # Sample data
├── frontend/
│   ├── index.html              # Main UI
│   └── static/                 # CSS, JavaScript
├── data/                        # 📊 RUNTIME DATA (NEW)
│   ├── vector_store/           # Vector indices
│   └── memory/                 # Conversation history
├── requirements.txt
├── start_agents.py             # Agent startup script (NEW)
├── test_agents.py              # Agent test suite (NEW)
└── README_AGENTS.md            # Agent documentation (NEW)
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- An API key from one of:
  - [OpenAI](https://platform.openai.com/api-keys)
  - [Anthropic](https://console.anthropic.com/)
  - [Google AI Studio](https://makersuite.google.com/app/apikey)

### Installation

1. **Clone or navigate to the project directory**

2. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```powershell
   # Copy example configuration
   cp .env.example .env
   
   # Edit .env and add your API key
   # For example, if using Gemini:
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your-api-key-here
   
   # Agent configuration (optional, has defaults)
   ENABLE_AGENTS=true
   VECTOR_STORE_TYPE=faiss
   ```

4. **Start with Agent System** (Recommended)
   ```powershell
   # Automated startup with checks
   python start_agents.py
   
   # Or start manually
   python run.py
   ```

5. **Test Agent System** (Optional)
   ```powershell
   # Run comprehensive tests
   python test_agents.py
   ```

4. **Run the application**
   ```powershell
   python run.py
   ```

5. **Access the application**
   - Web UI: http://localhost:8000
   - API Docs: http://localhost:8000/api/docs
   - Health Check: http://localhost:8000/health

---

## 🐳 Docker Deployment

### Using Docker

```powershell
# Build the image
docker build -t talk-to-data .

# Run the container
docker run -d \
  -p 8000:8000 \
  -e GEMINI_API_KEY=your-key-here \
  -v ${PWD}/database:/app/database \
  --name talk-to-data \
  talk-to-data
```

### Using Docker Compose

```powershell
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

---

## 💡 Usage Examples

### Natural Language Queries

Ask questions in plain English:

- "Show me the top 5 products by revenue this year"
- "What's the average salary by department?"
- "Which customers have spent over $1000?"
- "Monthly sales trend for 2024"
- "Customer distribution across cities"

### API Usage

```python
import requests

# Generate SQL from natural language
response = requests.post("http://localhost:8000/api/query", json={
    "question": "Top 10 customers by total spending"
})

sql_query = response.json()["sql"]

# Execute the query
response = requests.post("http://localhost:8000/api/execute", json={
    "sql": sql_query,
    "question": "Top 10 customers by total spending"
})

results = response.json()["data"]
```

### Export Data

```python
# Export results as CSV
response = requests.post("http://localhost:8000/api/export/", json={
    "data": results,
    "format": "csv",
    "filename": "customer_report"
})

with open("customer_report.csv", "wb") as f:
    f.write(response.content)
```

---

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_PROVIDER` | LLM provider (openai/anthropic/gemini) | `gemini` |
| `GEMINI_API_KEY` | Google Gemini API key | - |
| `OPENAI_API_KEY` | OpenAI API key | - |
| `ANTHROPIC_API_KEY` | Anthropic API key | - |
| `DATABASE_TYPE` | Database type (sqlite/postgresql) | `sqlite` |
| `API_PORT` | Server port | `8000` |
| `ENABLE_AUTH` | Enable API authentication | `false` |
| `RATE_LIMIT_PER_MINUTE` | Rate limit | `60` |
| `LOG_LEVEL` | Logging level | `INFO` |

See [.env.example](.env.example) for all configuration options.

---

## 🔐 Production Deployment

### Enable Authentication

```bash
# Generate a secure API key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Add to .env
ENABLE_AUTH=true
API_KEY=your-generated-key-here
```

### Use with Authentication

```python
headers = {"X-API-Key": "your-api-key-here"}
response = requests.post("http://localhost:8000/api/query", 
                        json={"question": "..."}, 
                        headers=headers)
```

### PostgreSQL Database

```bash
# Update .env
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://user:password@localhost:5432/analytics_db
```

### Monitoring & Metrics

- **Health Check**: `GET /health`
- **Performance Metrics**: `GET /api/metrics`
- **Logs**: `logs/app_YYYY-MM-DD.log`
- **Error Logs**: `logs/error_YYYY-MM-DD.log`

---

## 📊 Sample Database Schema

The application includes a realistic e-commerce analytics database:

- **customers**: Customer demographics and segments
- **products**: Product catalog with categories and pricing
- **orders**: Order history and shipping details
- **order_items**: Line items and transaction details
- **employees**: HR data including salaries and departments

Sample data includes:
- 300+ customers across 20 US cities
- 150+ products in 5 categories
- 1000+ orders with realistic patterns
- 75+ employees across 7 departments

---

## 🧪 Testing

```powershell
# Run tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=backend --cov-report=html

# Test specific module
pytest tests/test_app.py -v
```

---

## 📚 API Documentation

Interactive API documentation is available at:
- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

### Main Endpoints

- `POST /api/query` - Generate SQL from natural language
- `POST /api/execute` - Execute SQL query
- `GET /api/schema` - Get database schema
- `POST /api/export/` - Export data (CSV/JSON)
- `GET /api/metrics` - Performance metrics
- `GET /health` - Health check

---

## 🛠️ Development

### Setup Development Environment

```powershell
# Install dev dependencies
pip install -r requirements.txt

# Enable auto-reload
RELOAD=true python run.py
```

### Project Structure

- **Backend**: FastAPI + SQLAlchemy
- **Frontend**: Vanilla JavaScript + Chart.js
- **Database**: SQLite (default) or PostgreSQL
- **LLM**: OpenAI / Anthropic / Gemini

---

## 🔍 Troubleshooting

### Common Issues

**1. No LLM API key configured**
```
Solution: Add your API key to .env file
```

**2. Database initialization fails**
```
Solution: Delete database/analytics.db and restart
```

**3. Port already in use**
```
Solution: Change API_PORT in .env or stop conflicting service
```

**4. Rate limit exceeded**
```
Solution: Increase RATE_LIMIT_PER_MINUTE in .env
```

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🙏 Acknowledgments

- **FastAPI** - Modern Python web framework
- **LangChain** - LLM orchestration
- **Chart.js** - Data visualization
- **SQLAlchemy** - Database ORM
- **Loguru** - Advanced logging

---

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check the [API Documentation](http://localhost:8000/api/docs)
- Review the logs in `logs/` directory

---

**Built with ❤️ for data enthusiasts and SQL learners**
