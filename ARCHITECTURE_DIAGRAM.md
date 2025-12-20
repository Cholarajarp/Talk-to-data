# Talk-to-Data Architecture Documentation

## 📊 Visual Architecture Diagrams

### System Architecture

```mermaid
graph TB
    UI[USER INTERFACE<br/>Web UI / API / Command Line]
    API[FASTAPI GATEWAY<br/>POST /api/query/analyze]
    ORCH[AGENT ORCHESTRATOR<br/>Coordinates all agents and workflow]
    
    PLANNER[PLANNER<br/>AGENT]
    SCHEMA[SCHEMA<br/>AGENT<br/>RAG]
    SQLGEN[SQL<br/>GENERATOR<br/>AGENT]
    
    VECTOR[VECTOR<br/>STORE<br/>FAISS]
    VALIDATOR[SQL<br/>VALIDATOR<br/>TOOL]
    EXECUTOR[SQL<br/>EXECUTOR<br/>TOOL]
    
    INSIGHT[INSIGHT<br/>AGENT]
    VIZ[VIZ<br/>AGENT]
    MEMORY[MEMORY<br/>AGENT]
    
    RESPONSE[COMPREHENSIVE RESPONSE<br/>SQL + Data + Insights + Charts + Follow-ups]
    
    UI --> API
    API --> ORCH
    ORCH --> PLANNER
    ORCH --> SCHEMA
    ORCH --> SQLGEN
    
    SCHEMA --> VECTOR
    SQLGEN --> VALIDATOR
    VALIDATOR --> EXECUTOR
    
    EXECUTOR --> INSIGHT
    EXECUTOR --> VIZ
    EXECUTOR --> MEMORY
    
    INSIGHT --> RESPONSE
    VIZ --> RESPONSE
    MEMORY --> RESPONSE
    
    style UI fill:#2196F3,stroke:#1565C0,color:#fff
    style API fill:#E3F2FD,stroke:#1976D2
    style ORCH fill:#4CAF50,stroke:#2E7D32,color:#fff
    style PLANNER fill:#E3F2FD,stroke:#1976D2
    style SCHEMA fill:#4DB6AC,stroke:#00695C,color:#fff
    style SQLGEN fill:#E3F2FD,stroke:#1976D2
    style VECTOR fill:#E3F2FD,stroke:#1976D2
    style VALIDATOR fill:#FFD54F,stroke:#F57F17
    style EXECUTOR fill:#FFD54F,stroke:#F57F17
    style INSIGHT fill:#81C784,stroke:#388E3C,color:#fff
    style VIZ fill:#FF8A65,stroke:#D84315,color:#fff
    style MEMORY fill:#81C784,stroke:#388E3C,color:#fff
    style RESPONSE fill:#66BB6A,stroke:#2E7D32,color:#fff
```

### Data Flow Architecture

```mermaid
flowchart TD
    START[Natural Language Query]
    PHASE1[PHASE 1: REQUEST RECEPTION<br/>FastAPI Gateway → Validation]
    PHASE2[PHASE 2: UNDERSTANDING<br/>Planner Agent → Intent Analysis]
    PHASE3[PHASE 3: SCHEMA DISCOVERY<br/>Schema Agent → RAG → Vector Search]
    PHASE4[PHASE 4: SQL GENERATION<br/>SQL Generator → Validator]
    PHASE5[PHASE 5: EXECUTION<br/>SQL Executor → Database Query]
    PHASE6[PHASE 6: PARALLEL ANALYSIS<br/>Insight + Viz + Memory Agents]
    PHASE7[PHASE 7: RESPONSE ASSEMBLY<br/>Orchestrator Combines All Outputs]
    END[COMPREHENSIVE JSON RESPONSE<br/>✓ SQL ✓ Data ✓ Insights ✓ Charts ✓ Follow-ups]
    
    START --> PHASE1
    PHASE1 --> PHASE2
    PHASE2 --> PHASE3
    PHASE3 --> PHASE4
    PHASE4 --> PHASE5
    PHASE5 --> PHASE6
    PHASE6 --> PHASE7
    PHASE7 --> END
    
    style START fill:#FFF9C4,stroke:#F57F17
    style PHASE1 fill:#C8E6C9,stroke:#2E7D32
    style PHASE2 fill:#C8E6C9,stroke:#2E7D32
    style PHASE3 fill:#C8E6C9,stroke:#2E7D32
    style PHASE4 fill:#C8E6C9,stroke:#2E7D32
    style PHASE5 fill:#C8E6C9,stroke:#2E7D32
    style PHASE6 fill:#FFE0B2,stroke:#E65100
    style PHASE7 fill:#C8E6C9,stroke:#2E7D32
    style END fill:#81C784,stroke:#388E3C,color:#fff
```

### RAG Pipeline

```mermaid
flowchart TD
    subgraph PREP[" PREPARATION PHASE - One-time Setup "]
        DB[(Database<br/>Schema)]
        DOCS[Document Creation<br/>Tables • Columns • Relationships]
        EMBED[Embedding Generation<br/>all-MiniLM-L6-v2<br/>384 dimensions]
        STORE[(Vector Store<br/>FAISS)]
        
        DB --> DOCS
        DOCS --> EMBED
        EMBED --> STORE
    end
    
    subgraph QUERY[" QUERY-TIME PHASE - Real-time "]
        Q[User Question]
        QEMBED[Query Embedding<br/>Same model]
        SEARCH[Semantic Search<br/>FAISS<br/>Cosine Similarity]
        TOPK[Top-K Results<br/>products 0.92<br/>order_items 0.85]
        CONTEXT[Context Assembly<br/>Rich Schema Context]
        SQLOUT[SQL Generation<br/>Using Intent + Context]
        
        Q --> QEMBED
        QEMBED --> SEARCH
        SEARCH --> TOPK
        TOPK --> CONTEXT
        CONTEXT --> SQLOUT
    end
    
    STORE -.->|Searches| SEARCH
    
    RESULT[Comprehensive Response<br/>✓ Schema ✓ SQL ✓ Results ✓ Insights]
    SQLOUT --> RESULT
    
    style PREP fill:#E0F2F1,stroke:#00695C
    style QUERY fill:#FFF3E0,stroke:#E65100
    style DB fill:#4DB6AC,stroke:#00695C,color:#fff
    style STORE fill:#4DB6AC,stroke:#00695C,color:#fff
    style SEARCH fill:#7E57C2,stroke:#512DA8,color:#fff
    style RESULT fill:#66BB6A,stroke:#2E7D32,color:#fff
```

---

## System Architecture Overview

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



This visualization shows how all components work together in the agent-based SQL analyst system!

