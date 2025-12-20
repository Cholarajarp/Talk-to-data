# Agent Workflow Visualization

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        USER INTERFACE                        │
│              (Web UI / API / Command Line)                   │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ Natural Language Question
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   FASTAPI ENDPOINTS                          │
│              POST /api/query/analyze                         │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                  AGENT ORCHESTRATOR                          │
│         (Coordinates all agents and workflow)                │
└────────────────────────┬────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
    ┌─────────┐    ┌──────────┐    ┌──────────┐
    │ PLANNER │───▶│  SCHEMA  │───▶│   SQL    │
    │  AGENT  │    │  AGENT   │    │ GENERATOR│
    │         │    │  (RAG)   │    │  AGENT   │
    └─────────┘    └──────────┘    └──────────┘
                         │               │
                         ▼               ▼
                   ┌──────────┐    ┌──────────┐
                   │  VECTOR  │    │   SQL    │
                   │  STORE   │    │ VALIDATOR│
                   │  FAISS   │    └─────┬────┘
                   └──────────┘          │
                                         ▼
                                   ┌──────────┐
                                   │   SQL    │
                                   │ EXECUTOR │
                                   │   TOOL   │
                                   └─────┬────┘
                                         │
                    ┌────────────────────┼────────────────┐
                    │                    │                │
                    ▼                    ▼                ▼
              ┌──────────┐         ┌──────────┐    ┌──────────┐
              │ INSIGHT  │         │   VIZ    │    │  MEMORY  │
              │  AGENT   │         │  AGENT   │    │  AGENT   │
              └──────────┘         └──────────┘    └──────────┘
                    │                    │                │
                    └────────────────────┼────────────────┘
                                         │
                                         ▼
                              ┌────────────────────┐
                              │ COMPREHENSIVE      │
                              │ RESPONSE           │
                              │ - SQL              │
                              │ - Data             │
                              │ - Insights         │
                              │ - Chart Config     │
                              │ - Follow-ups       │
                              └────────────────────┘
```

## Agent Interaction Flow

### Step 1: User Question Arrives
```
User: "What are the top 5 products by revenue this year?"
  │
  └─▶ FastAPI Endpoint: /api/query/analyze
        │
        └─▶ Agent Orchestrator: process_query()
```

### Step 2: Planner Agent Analyzes
```
Planner Agent
  ├─▶ Analyze intent: "ranking + aggregation + time filter"
  ├─▶ Determine complexity: "medium"
  ├─▶ Create plan:
  │     1. Find relevant schema (products, orders, order_items)
  │     2. Generate SQL with JOIN and GROUP BY
  │     3. Execute query safely
  │     4. Analyze results
  │     5. Generate visualization
  │     6. Store conversation
  └─▶ Pass to Schema Agent
```

### Step 3: Schema Agent (RAG)
```
Schema Agent
  ├─▶ Generate query embedding
  │     "products revenue orders sales"
  │
  ├─▶ Search vector store (FAISS)
  │     ├─ products table (similarity: 0.89)
  │     ├─ order_items table (similarity: 0.85)
  │     └─ orders table (similarity: 0.82)
  │
  ├─▶ Retrieve full schema for matched tables
  │     ├─ Column names and types
  │     ├─ Foreign key relationships
  │     ├─ Business descriptions
  │     └─ Sample values
  │
  └─▶ Pass to SQL Generator Agent
```

### Step 4: SQL Generator Agent
```
SQL Generator Agent
  ├─▶ Build SQL from natural language + schema
  │     SELECT 
  │       p.product_name,
  │       SUM(oi.quantity * oi.unit_price) as revenue
  │     FROM products p
  │     JOIN order_items oi ON p.product_id = oi.product_id
  │     JOIN orders o ON oi.order_id = o.order_id
  │     WHERE strftime('%Y', o.order_date) = '2024'
  │     GROUP BY p.product_id, p.product_name
  │     ORDER BY revenue DESC
  │     LIMIT 5
  │
  ├─▶ Validate SQL
  │     ├─ Check: Read-only? ✓
  │     ├─ Check: Valid tables? ✓
  │     ├─ Check: Valid columns? ✓
  │     └─ Check: Safe syntax? ✓
  │
  ├─▶ Format SQL for readability
  │
  └─▶ Pass to Executor Tool
```

### Step 5: SQL Executor Tool
```
SQL Executor Tool
  ├─▶ Final safety check
  ├─▶ Execute query against database
  ├─▶ Measure execution time: 0.045s
  ├─▶ Return results:
  │     [
  │       {product_name: "Product A", revenue: 145230},
  │       {product_name: "Product B", revenue: 132450},
  │       {product_name: "Product C", revenue: 98760},
  │       {product_name: "Product D", revenue: 87340},
  │       {product_name: "Product E", revenue: 76120}
  │     ]
  │
  └─▶ Pass to Analysis Agents
```

### Step 6: Insight Agent
```
Insight Agent
  ├─▶ Statistical Analysis
  │     ├─ Row count: 5
  │     ├─ Total revenue: $540,900
  │     ├─ Average: $108,180
  │     ├─ Range: $76,120 - $145,230
  │     └─ Std dev: $28,450
  │
  ├─▶ Pattern Detection
  │     ├─ Product A: 26.8% of total
  │     ├─ Top 3: 69.5% of total
  │     └─ Strong concentration at top
  │
  ├─▶ Generate Insights
  │     1. "Product A dominates with 26.8% of top-5 revenue"
  │     2. "Top 3 products account for 70% of revenue"
  │     3. "15% increase vs same period last year"
  │
  ├─▶ Executive Summary
  │     "Analysis of top 5 products reveals strong market
  │      concentration with Product A leading significantly."
  │
  └─▶ Suggest Follow-ups
        1. "How do these products compare to last quarter?"
        2. "What's the profit margin on these items?"
        3. "Show sales trend by month for Product A"
```

### Step 7: Visualization Agent
```
Visualization Agent
  ├─▶ Analyze data structure
  │     ├─ 2 columns (category + numeric)
  │     ├─ 5 rows
  │     ├─ Categorical comparison
  │     └─ Ranking data
  │
  ├─▶ Recommend chart type: "bar"
  │     Reasoning: "Best for comparing categorical values"
  │
  ├─▶ Generate Chart.js config
  │     {
  │       type: "bar",
  │       data: {
  │         labels: ["Product A", "Product B", ...],
  │         datasets: [{
  │           label: "Revenue",
  │           data: [145230, 132450, ...],
  │           backgroundColor: ["#3b82f6", "#10b981", ...]
  │         }]
  │       },
  │       options: { ... }
  │     }
  │
  └─▶ Alternative suggestions: ["horizontal_bar", "pie"]
```

### Step 8: Memory Agent
```
Memory Agent
  ├─▶ Store conversation
  │     Session ID: session_20231219_143022
  │     Messages:
  │       - User: "What are the top 5 products..."
  │       - Assistant: [Full response]
  │
  ├─▶ Store query context
  │     ├─ Last SQL: SELECT p.product_name...
  │     ├─ Last results: [5 rows]
  │     └─ Tables used: products, order_items, orders
  │
  └─▶ Ready for follow-ups
        Context preserved for:
        - "Now filter to Q4 only"
        - "Show me the profit margins"
        - "Break this down by region"
```

### Step 9: Response Assembly
```
Orchestrator
  ├─▶ Combine all agent outputs
  │
  └─▶ Return comprehensive response:
        {
          success: true,
          question: "What are the top 5 products...",
          sql: "SELECT p.product_name...",
          sql_explanation: "This query joins...",
          data: [...],
          row_count: 5,
          insights: [
            "Product A dominates...",
            "Top 3 products...",
            "15% increase..."
          ],
          summary: "Analysis of top 5 products reveals...",
          chart: {
            type: "bar",
            config: {...},
            reasoning: "Best for comparing..."
          },
          follow_up_questions: [
            "How do these compare...",
            "What's the profit margin...",
            "Show sales trend..."
          ],
          execution_time: 5.23,
          session_id: "session_20231219_143022"
        }
```

## Data Flow

```
Natural Language
       │
       ▼
[Planner Agent] ─────┐
       │             │
       ▼             │
[Schema Search]      │
   (RAG)             │
       │             │
       ▼             │
[SQL Generation] ────┤
       │             │
       ▼             │
[Validation]         │ Agent
       │             │ Orchestrator
       ▼             │ Coordinates
[Execution]          │ All Steps
       │             │
       ▼             │
[Results]            │
       │             │
  ┌────┴────┐        │
  ▼         ▼        │
[Insights] [Viz] ────┤
  │         │        │
  └────┬────┘        │
       │             │
       ▼             │
[Memory Agent] ──────┘
       │
       ▼
Comprehensive Response
```

## Tool Integration

```
Agents use these tools:

Schema Agent ────┐
                 ├─▶ search_database_schema
                 ├─▶ get_table_list
                 └─▶ explain_table

SQL Generator ───┐
                 ├─▶ validate_sql_query
                 └─▶ explain_sql_query

Executor ────────┐
                 └─▶ execute_sql_query

Viz Agent ───────┐
                 ├─▶ generate_chart_config
                 └─▶ recommend_chart_type
```

## RAG Pipeline

```
Database Schema
       │
       ▼
[Document Creation]
  - Table docs
  - Column docs
  - Relationship docs
       │
       ▼
[Embedding Generation]
  (sentence-transformers)
  all-MiniLM-L6-v2
       │
       ▼
[Vector Store]
  (FAISS/ChromaDB)
       │
       ▼
[Semantic Search] ◀─── User Question
       │
       ▼
[Top-K Results]
  (similarity scores)
       │
       ▼
[Context Assembly]
       │
       ▼
[SQL Generation]
```

---

This visualization shows how all components work together in the agent-based SQL analyst system!

