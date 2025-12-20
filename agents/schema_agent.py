"""
Schema Agent - RAG-powered database schema understanding.

Responsibilities:
- Retrieve relevant schema using vector search
- Understand table relationships
- Provide schema context to other agents
- Answer schema-related questions
"""
from typing import Dict, Any, List, Optional
from loguru import logger
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.config import settings
from rag.vector_store import VectorStore
from rag.schema_embeddings import SchemaEmbeddings
from database.db_manager import db_manager


class SchemaAgent:
    """
    RAG-powered agent for schema retrieval and understanding.

    Uses vector search to find relevant tables and columns based on:
    - User question semantics
    - Business terminology
    - Column descriptions
    """

    def __init__(self):
        """Initialize Schema Agent with RAG components."""
        self.llm = self._initialize_llm()

        # Initialize RAG components
        self.embeddings = SchemaEmbeddings()
        self.vector_store = VectorStore(
            store_type="faiss",
            persist_directory="./data/vector_store"
        )

        # Load or initialize embeddings
        self._initialize_embeddings()

        logger.info("Schema Agent initialized with RAG")

    def _initialize_llm(self):
        """Initialize LLM for schema interpretation."""
        provider = settings.llm_provider

        if provider == "openai":
            return ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0
            )
        elif provider == "anthropic":
            return ChatAnthropic(
                model=settings.anthropic_model,
                api_key=settings.anthropic_api_key,
                temperature=0
            )
        elif provider == "gemini":
            return ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                temperature=0
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    def _initialize_embeddings(self):
        """Initialize or load schema embeddings."""
        try:
            # Try to load existing index
            self.vector_store.load()

            # Check if we have documents
            if len(self.vector_store.documents) == 0:
                logger.info("No existing embeddings found, creating new ones")
                self._create_embeddings()
            else:
                logger.info(f"Loaded {len(self.vector_store.documents)} schema documents")

        except Exception as e:
            logger.warning(f"Could not load embeddings: {e}, creating new ones")
            self._create_embeddings()

    def _create_embeddings(self):
        """Create embeddings from current database schema."""
        # Get schema from database
        schema = db_manager.get_schema()

        if not schema.get("success"):
            logger.error("Failed to get database schema")
            return

        # Create documents
        documents = self.embeddings.create_schema_documents(schema)

        if not documents:
            logger.warning("No documents created from schema")
            return

        # Generate embeddings
        embedded_docs = self.embeddings.embed_documents(documents)

        # Add to vector store
        self.vector_store.add_documents(embedded_docs)

        # Persist
        self.vector_store.save()

        logger.info(f"Created and persisted {len(embedded_docs)} schema embeddings")

    async def retrieve_schema(
        self,
        user_question: str,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Retrieve relevant schema based on user question using RAG.

        Args:
            user_question: User's natural language question
            top_k: Number of relevant schema elements to retrieve

        Returns:
            Dict with relevant tables, columns, and context
        """
        try:
            logger.info(f"Retrieving schema for: {user_question}")

            # Generate query embedding
            query_embedding = self.embeddings.embed_query(user_question)

            # Search vector store
            results = self.vector_store.search(
                query_embedding=query_embedding,
                top_k=top_k
            )

            if not results:
                logger.warning("No relevant schema found")
                return {
                    "success": False,
                    "error": "No relevant schema found for question"
                }

            # Process results
            relevant_tables = self._extract_tables_from_results(results)

            # Get full schema for relevant tables
            full_schema = await self._get_detailed_schema(relevant_tables)

            # Generate context explanation
            context = await self._generate_schema_context(
                user_question,
                results,
                full_schema
            )

            return {
                "success": True,
                "relevant_tables": relevant_tables,
                "schema": full_schema,
                "context": context,
                "similarity_scores": [r["similarity_score"] for r in results],
                "retrieved_elements": len(results)
            }

        except Exception as e:
            logger.error(f"Error retrieving schema: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _extract_tables_from_results(
        self,
        results: List[Dict[str, Any]]
    ) -> List[str]:
        """Extract unique table names from search results."""
        tables = set()
        for result in results:
            metadata = result.get("metadata", {})
            if "table_name" in metadata:
                tables.add(metadata["table_name"])
        return sorted(list(tables))

    async def _get_detailed_schema(
        self,
        table_names: List[str]
    ) -> Dict[str, Any]:
        """Get detailed schema for specific tables."""
        schema = db_manager.get_schema()

        if not schema.get("success"):
            return {}

        # Filter to relevant tables
        relevant_schema = {}
        for table_name in table_names:
            if table_name in schema["tables"]:
                relevant_schema[table_name] = schema["tables"][table_name]

        return relevant_schema

    async def _generate_schema_context(
        self,
        user_question: str,
        search_results: List[Dict[str, Any]],
        schema: Dict[str, Any]
    ) -> str:
        """
        Generate natural language explanation of relevant schema.

        Args:
            user_question: User's question
            search_results: RAG search results
            schema: Detailed schema info

        Returns:
            Human-readable schema explanation
        """
        # Build context from search results
        context_parts = []
        for result in search_results[:3]:  # Top 3 results
            context_parts.append(f"- {result['text'][:200]}")

        prompt = f"""Based on this user question and database schema, provide a concise explanation of the relevant tables and columns:

Question: {user_question}

Relevant Schema Elements:
{chr(10).join(context_parts)}

Available Tables: {', '.join(schema.keys())}

Provide a brief (2-3 sentences) explanation of which tables and columns are most relevant for this question."""

        messages = [
            SystemMessage(content="You are a database schema expert."),
            HumanMessage(content=prompt)
        ]

        response = await self.llm.ainvoke(messages)
        return response.content

    def get_table_relationships(
        self,
        table_names: List[str]
    ) -> Dict[str, List[str]]:
        """
        Identify foreign key relationships between tables.

        Args:
            table_names: List of table names

        Returns:
            Dict mapping tables to their related tables
        """
        schema = db_manager.get_schema()
        relationships = {}

        for table_name in table_names:
            if table_name not in schema.get("tables", {}):
                continue

            table_info = schema["tables"][table_name]
            related = []

            # Check foreign keys
            for column in table_info.get("columns", []):
                if column.get("foreign_key"):
                    fk_table = column["foreign_key"].split("(")[0].strip()
                    if fk_table not in related:
                        related.append(fk_table)

            relationships[table_name] = related

        return relationships

    async def explain_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Provide detailed explanation of a specific table.

        Args:
            table_name: Name of table to explain

        Returns:
            Detailed table information with business context
        """
        try:
            # Get table info from vector store
            table_info = self.vector_store.get_table_info(table_name)

            if "error" in table_info:
                return {
                    "success": False,
                    "error": table_info["error"]
                }

            # Generate explanation using LLM
            columns_desc = "\n".join([
                f"- {col['name']} ({col['type']}): {col['description']}"
                for col in table_info.get("columns", [])
            ])

            prompt = f"""Explain this database table in business terms:

Table: {table_name}
Description: {table_info['description']}

Columns:
{columns_desc}

Provide a clear business explanation of what this table represents and what kind of questions it can answer."""

            messages = [
                SystemMessage(content="You are a data analyst explaining database structure."),
                HumanMessage(content=prompt)
            ]

            response = await self.llm.ainvoke(messages)

            return {
                "success": True,
                "table_name": table_name,
                "table_info": table_info,
                "explanation": response.content
            }

        except Exception as e:
            logger.error(f"Error explaining schema: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def search_columns(
        self,
        search_term: str,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for columns matching a term.

        Args:
            search_term: Term to search for
            top_k: Number of results

        Returns:
            List of matching columns with metadata
        """
        # Generate embedding for search term
        query_embedding = self.embeddings.embed_query(search_term)

        # Search
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k
        )

        # Filter to columns only
        columns = [
            r for r in results
            if r.get("metadata", {}).get("type") == "column"
        ]

        return columns

    def get_all_tables(self) -> List[str]:
        """Get list of all available tables."""
        return self.vector_store.get_all_tables()

    def refresh_embeddings(self):
        """Refresh embeddings from current database schema."""
        logger.info("Refreshing schema embeddings")
        self._create_embeddings()


# Global instance
schema_agent = None


def get_schema_agent() -> SchemaAgent:
    """Get or create schema agent singleton."""
    global schema_agent
    if schema_agent is None:
        schema_agent = SchemaAgent()
    return schema_agent

