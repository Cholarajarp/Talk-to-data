"""
Planner Agent - Orchestrates the entire query workflow.

Responsibilities:
- Understand user intent
- Break complex queries into steps
- Decide which tools/agents to call
- Coordinate multi-step analysis
"""
from typing import Dict, Any, List, Optional
from loguru import logger
# LangChain imports
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.config import settings
from backend.utils.schema_cache import get_schema_cache, get_schema_validator, get_query_optimizer


class PlannerAgent:
    """
    Main orchestration agent that plans and coordinates the analysis workflow.

    This agent:
    1. Analyzes user questions to understand intent
    2. Breaks down complex queries into executable steps
    3. Decides which specialized agents to invoke
    4. Maintains conversation flow
    """

    def __init__(self, tools: List[Any] = None):
        """
        Initialize Planner Agent.

        Args:
            tools: List of LangChain tools available to the agent
        """
        self.tools = tools or []
        self.llm = self._initialize_llm()
        self.agent_executor = None
        
        # Initialize advanced features
        self.schema_cache = get_schema_cache()
        self.schema_validator = None  # Will be initialized when schema is loaded
        self.query_optimizer = None  # Will be initialized when schema is loaded

        if self.tools:
            self._setup_agent()

        logger.info("Planner Agent initialized with advanced schema features")

    def _initialize_llm(self):
        """Initialize LLM based on provider configuration."""
        provider = settings.llm_provider

        if provider == "openai":
            return ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0.1,
                streaming=True
            )
        elif provider == "anthropic":
            return ChatAnthropic(
                model=settings.anthropic_model,
                api_key=settings.anthropic_api_key,
                temperature=0.1
            )
        elif provider == "gemini":
            return ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                temperature=0.1
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")

    def _setup_agent(self):
        """Setup agent system prompt (simplified - no AgentExecutor needed)."""
        # Store system prompt as instance variable for use in agent execution
        self.system_prompt = """You are a Principal Data Analyst AI Agent - an expert at understanding business questions and planning SQL analysis workflows.

Your responsibilities:
1. **Understand Intent**: Parse user questions to identify what data they need
2. **Plan Steps**: Break complex queries into clear, logical steps
3. **Choose Tools**: Decide which tools/agents to use for each step
4. **Validate**: Ensure all steps are achievable with available schema
5. **Explain**: Provide clear reasoning for your plan

Available capabilities:
- Schema retrieval (RAG-powered with semantic search)
- SQL generation (safe, read-only, optimized)
- Query execution with validation
- Data analysis and insights extraction
- Visualization recommendations
- Multi-step query planning

Key rules:
- Always verify schema availability before generating SQL
- Break multi-part questions into separate queries
- Consider performance (avoid full table scans when possible)
- Suggest relevant follow-up questions
- Never assume column names - always check schema first
- Validate data types and constraints
- Use appropriate aggregations and filters

When planning, think step-by-step:
Step 1: Identify required tables/columns
Step 2: Retrieve schema context using RAG
Step 3: Validate schema and relationships
Step 4: Generate optimized SQL query
Step 5: Execute with safety checks
Step 6: Analyze results for patterns
Step 7: Generate business insights
Step 8: Recommend visualization type
Step 9: Suggest follow-up questions
"""
        # Note: We use direct LLM calls instead of AgentExecutor for simplicity

    async def plan_query(
        self,
        user_question: str,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Analyze user question and create execution plan.

        Args:
            user_question: Natural language question from user
            chat_history: Previous conversation context

        Returns:
            Dict with plan, steps, and reasoning
        """
        try:
            logger.info(f"Planning query: {user_question}")
            logger.info(f"Chat history input: {chat_history}")

            # Convert chat history to messages
            history_messages = []
            logger.info("About to convert chat history...")
            if chat_history:
                for msg in chat_history:
                    if msg["role"] == "user":
                        history_messages.append(HumanMessage(content=msg["content"]))
                    elif msg["role"] == "assistant":
                        history_messages.append(AIMessage(content=msg["content"]))

            # If no agent executor, use direct planning
            logger.info(f"Agent executor is: {self.agent_executor}")
            logger.info(f"Tools available: {len(self.tools)}")
            
            if not self.agent_executor:
                logger.info("Using direct planning (no agent executor)")
                return await self._direct_plan(user_question, history_messages)

            # Execute agent with system prompt from instance variable
            logger.info("Using agent executor")
            result = await self.agent_executor.ainvoke({
                "input": user_question,
                "chat_history": history_messages,
                "system_prompt": self.system_prompt,
                "tools": self.tools,
                "tool_names": ", ".join([tool.name for tool in self.tools])
            })

            return {
                "success": True,
                "question": user_question,
                "plan": result.get("output"),
                "steps": self._extract_steps(result),
                "intermediate_steps": result.get("intermediate_steps", []),
                "reasoning": "Agent-based planning completed"
            }

        except Exception as e:
            logger.error(f"Error in plan_query: {e}", exc_info=True)
            
            # Provide helpful error context
            error_context = {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__,
                "question": user_question,
                "troubleshooting": self._get_error_troubleshooting(e)
            }
            
            return error_context

    def _get_error_troubleshooting(self, error: Exception) -> str:
        """
        Provide troubleshooting tips based on error type.

        Args:
            error: Exception that occurred

        Returns:
            Troubleshooting message
        """
        error_str = str(error).lower()
        
        if str(error) == "'error'":
            return "Gemini API Error - Likely Quota Exceeded or Invalid Response. Please check your API key and quota."
        elif "system_prompt" in error_str:
            return "System prompt variable error - this has been fixed. Please restart the agent."
        elif "api" in error_str and "key" in error_str:
            return "API key error - check your .env file for correct API keys."
        elif "model" in error_str:
            return "Model error - verify your model name is correct (e.g., gemini-2.0-flash-exp)."
        elif "rate" in error_str or "quota" in error_str:
            return "Rate limit reached - wait a moment and try again."
        elif "timeout" in error_str:
            return "Request timeout - the API may be slow. Try again."
        elif "connection" in error_str:
            return "Connection error - check your internet connection."
        else:
            return "Unexpected error - check logs for details."

    async def _direct_plan(
        self,
        user_question: str,
        chat_history: List[Any]
    ) -> Dict[str, Any]:
        """
        Create plan using direct LLM call (when tools not available).

        Args:
            user_question: User's natural language question
            chat_history: Previous messages

        Returns:
            Planning result
        """
        logger.info(f"_direct_plan called with question: {user_question[:50]}...")
        logger.info(f"Chat history type: {type(chat_history)}, length: {len(chat_history) if chat_history else 0}")
        
        planning_prompt = f"""Analyze this data analysis question and create a detailed execution plan:

Question: {user_question}

Provide a step-by-step plan in this format:

**Analysis Plan:**

**Step 1: Schema Discovery**
- Identify required tables and columns
- Use RAG to retrieve relevant schema information

**Step 2: SQL Generation**
- Generate optimized SQL query
- Ensure read-only operations
- Validate column references

**Step 3: Query Execution**
- Execute SQL safely
- Capture results and metadata

**Step 4: Data Analysis**
- Analyze results for trends
- Identify anomalies or insights
- Calculate key metrics

**Step 5: Visualization**
- Recommend best chart type
- Generate visualization config

**Step 6: Summary**
- Provide business insights
- Suggest follow-up questions

Please provide the complete plan now."""

        messages = [
            SystemMessage(content="You are an expert data analyst planning agent."),
            *chat_history,
            HumanMessage(content=planning_prompt)
        ]

        try:
            logger.info("About to call LLM...")
            response = await self.llm.ainvoke(messages)
            logger.info(f"LLM response received, type: {type(response)}")
            logger.info(f"Response content type: {type(response.content)}")
            
            # Handle response content (could be string or list)
            if isinstance(response.content, list):
                # Gemini sometimes returns list of content parts
                plan_text = " ".join(str(part) for part in response.content)
                logger.info(f"LLM returned list content, joined into text of length {len(plan_text)}")
            else:
                plan_text = response.content
                logger.info(f"LLM returned string content of length {len(plan_text)}")

            # Extract steps
            steps = self._parse_plan_steps(plan_text)
            logger.info(f"Parsed {len(steps)} steps from plan")
        except KeyError as ke:
            if str(ke) == "'error'":
                logger.error("Caught known Gemini library KeyError: 'error'. This usually indicates a quota or API error that wasn't parsed correctly.")
            logger.error(f"LLM call failed with KeyError: {ke}", exc_info=True)
            raise
        except Exception as llm_error:
            logger.error(f"LLM call failed: {llm_error}, type: {type(llm_error)}", exc_info=True)
            raise

        return {
            "success": True,
            "question": user_question,
            "plan": plan_text,
            "steps": steps,
            "reasoning": "Direct LLM planning"
        }

    def _parse_plan_steps(self, plan_text: str) -> List[Dict[str, str]]:
        """Parse plan text to extract structured steps."""
        steps = []
        lines = plan_text.split('\n')
        current_step = None

        for line in lines:
            line = line.strip()
            if line.startswith('**Step'):
                if current_step:
                    steps.append(current_step)
                # Extract step number and title
                parts = line.split(':', 1)
                if len(parts) == 2:
                    current_step = {
                        "title": parts[1].strip().replace('**', ''),
                        "description": "",
                        "actions": []
                    }
            elif current_step and line.startswith('-'):
                current_step["actions"].append(line[1:].strip())
            elif current_step and line:
                current_step["description"] += line + " "

        if current_step:
            steps.append(current_step)

        return steps

    def _extract_steps(self, result: Dict[str, Any]) -> List[Dict[str, str]]:
        """Extract structured steps from agent result."""
        # Parse intermediate steps to structured format
        steps = []

        if "intermediate_steps" in result:
            for i, (action, observation) in enumerate(result["intermediate_steps"]):
                steps.append({
                    "step_number": i + 1,
                    "tool": action.tool if hasattr(action, 'tool') else "unknown",
                    "action": str(action),
                    "observation": str(observation)[:200]  # Truncate long observations
                })

        return steps

    def analyze_intent(self, user_question: str) -> Dict[str, Any]:
        """
        Quick intent analysis without full planning.

        Args:
            user_question: User's question

        Returns:
            Intent classification
        """
        question_lower = user_question.lower()

        # Classify intent
        intent = {
            "type": "unknown",
            "complexity": "simple",
            "requires_aggregation": False,
            "requires_join": False,
            "requires_filtering": False,
            "requires_comparison": False,
            "time_based": False
        }

        # Detection patterns
        if any(word in question_lower for word in ["compare", "vs", "versus", "difference"]):
            intent["type"] = "comparison"
            intent["requires_comparison"] = True
            intent["complexity"] = "medium"

        if any(word in question_lower for word in ["trend", "over time", "monthly", "yearly", "growth"]):
            intent["type"] = "trend_analysis"
            intent["time_based"] = True
            intent["requires_aggregation"] = True
            intent["complexity"] = "medium"

        if any(word in question_lower for word in ["top", "bottom", "best", "worst", "highest", "lowest"]):
            intent["type"] = "ranking"
            intent["requires_aggregation"] = True

        if any(word in question_lower for word in ["total", "sum", "average", "count", "mean"]):
            intent["type"] = "aggregation"
            intent["requires_aggregation"] = True

        if any(word in question_lower for word in ["by", "breakdown", "segment", "group"]):
            intent["requires_aggregation"] = True
            intent["complexity"] = "medium"

        if any(word in question_lower for word in ["where", "when", "who", "which"]):
            intent["requires_filtering"] = True

        # Multiple table indicators
        if any(word in question_lower for word in ["customer", "product", "order"]):
            table_count = sum([
                "customer" in question_lower,
                "product" in question_lower,
                "order" in question_lower
            ])
            if table_count > 1:
                intent["requires_join"] = True
                intent["complexity"] = "complex"

        logger.debug(f"Intent analysis: {intent}")
        return intent

    def load_schema(self, schema: Dict[str, Any]) -> bool:
        """
        Load schema into planner for validation and optimization.

        Args:
            schema: Database schema

        Returns:
            True if successful
        """
        try:
            # Initialize validator and optimizer
            self.schema_validator = get_schema_validator(schema)
            self.query_optimizer = get_query_optimizer(schema)

            # Cache schema
            self.schema_cache.set_schema(schema)

            logger.info("Schema loaded successfully into planner")
            return True
        except Exception as e:
            logger.error(f"Error loading schema: {e}")
            return False

    def validate_query_plan(
        self,
        query: str,
        plan: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate query and plan for correctness.

        Args:
            query: SQL query to validate
            plan: Execution plan

        Returns:
            Validation results with suggestions
        """
        if not self.schema_validator:
            return {
                "valid": True,
                "warning": "Schema validator not initialized"
            }

        # Validate columns in query
        column_validation = self.schema_validator.validate_query_columns(query)

        # Get optimization hints
        optimization = {}
        if self.query_optimizer:
            optimization = self.query_optimizer.analyze_query(query)

        return {
            "valid": column_validation["valid"],
            "column_issues": column_validation.get("issues", []),
            "warnings": column_validation.get("warnings", []),
            "optimization": optimization,
            "plan_valid": plan.get("success", False)
        }

    def get_column_suggestions(
        self,
        partial_name: str,
        table_name: Optional[str] = None
    ) -> List[str]:
        """
        Get column name suggestions.

        Args:
            partial_name: Partial column name
            table_name: Optional table to limit search

        Returns:
            List of suggested column names
        """
        if not self.schema_validator:
            return []

        return self.schema_validator.suggest_columns(
            partial_name,
            table_name=table_name
        )

    async def plan_with_validation(
        self,
        user_question: str,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Enhanced planning with validation and optimization.

        Args:
            user_question: Natural language question
            chat_history: Previous conversation

        Returns:
            Enhanced plan with validation results
        """
        # First, get the basic plan
        plan = await self.plan_query(user_question, chat_history)

        if not plan.get("success"):
            return plan

        # Add intent analysis
        plan["intent"] = self.analyze_intent(user_question)

        # Add schema suggestions if available
        if self.schema_validator:
            # Extract potential column/table references from question
            import re
            words = re.findall(r'\b\w+\b', user_question.lower())

            suggestions = {
                "tables": [],
                "columns": []
            }

            # Check for table suggestions
            for word in words:
                if len(word) > 3:  # Only check meaningful words
                    table_val = self.schema_validator.validate_table(word)
                    if not table_val["valid"] and table_val.get("suggestions"):
                        suggestions["tables"].extend(table_val["suggestions"])

            plan["suggestions"] = suggestions

        # Add complexity assessment
        plan["complexity"] = plan["intent"]["complexity"]

        logger.info(f"Enhanced planning complete for: {user_question}")
        return plan


# Global instance
planner_agent = None


def get_planner_agent(tools: List[Any] = None) -> PlannerAgent:
    """Get or create planner agent singleton."""
    global planner_agent
    if planner_agent is None:
        planner_agent = PlannerAgent(tools=tools)
    return planner_agent

