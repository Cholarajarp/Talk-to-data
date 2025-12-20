"""
Schema Embeddings Generator for RAG.

This module creates embeddings for database schema metadata:
- Table descriptions
- Column meanings
- Relationships
- Business definitions
- Sample queries
"""
from typing import List, Dict, Any
from loguru import logger
from sentence_transformers import SentenceTransformer
import os
import json


class SchemaEmbeddings:
    """Generate and manage schema embeddings for RAG."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize embedding model.

        Args:
            model_name: Name of sentence-transformer model
        """
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        logger.info(f"Embedding dimension: {self.embedding_dim}")

    def create_schema_documents(self, schema: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Convert database schema into documents for embedding.

        Args:
            schema: Database schema from db_manager

        Returns:
            List of documents with text and metadata
        """
        documents = []

        if not schema.get("success") or "tables" not in schema:
            logger.warning("Invalid schema format for embedding")
            return documents

        tables = schema["tables"]

        for table_name, table_info in tables.items():
            # Create table-level document
            table_doc = self._create_table_document(table_name, table_info)
            documents.append(table_doc)

            # Create column-level documents
            if "columns" in table_info:
                for column in table_info["columns"]:
                    col_doc = self._create_column_document(
                        table_name,
                        column,
                        table_info
                    )
                    documents.append(col_doc)

        logger.info(f"Created {len(documents)} schema documents for embedding")
        return documents

    def _create_table_document(
        self,
        table_name: str,
        table_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create document for table-level information."""
        columns = table_info.get("columns", [])
        column_names = [col["name"] for col in columns]

        # Build rich text description
        text = f"""
        Table: {table_name}
        Description: {self._get_table_description(table_name)}
        Columns: {', '.join(column_names)}
        Row count: {table_info.get('row_count', 'unknown')}
        Primary key: {self._get_primary_key(columns)}
        Foreign keys: {self._get_foreign_keys(table_info)}
        Business context: {self._get_business_context(table_name)}
        """

        return {
            "text": text.strip(),
            "metadata": {
                "type": "table",
                "table_name": table_name,
                "column_count": len(columns),
                "row_count": table_info.get("row_count", 0)
            }
        }

    def _create_column_document(
        self,
        table_name: str,
        column: Dict[str, Any],
        table_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create document for column-level information."""
        column_name = column["name"]
        column_type = column["type"]

        text = f"""
        Column: {table_name}.{column_name}
        Data type: {column_type}
        Description: {self._get_column_description(table_name, column_name)}
        Nullable: {column.get('nullable', True)}
        Sample values: {self._get_sample_values(table_name, column_name)}
        Usage context: {self._get_column_usage(table_name, column_name)}
        """

        return {
            "text": text.strip(),
            "metadata": {
                "type": "column",
                "table_name": table_name,
                "column_name": column_name,
                "data_type": column_type
            }
        }

    def _get_table_description(self, table_name: str) -> str:
        """Get business description for table."""
        descriptions = {
            "customers": "Customer information including demographics, contact details, and segmentation",
            "products": "Product catalog with pricing, inventory, and categorization",
            "orders": "Customer orders with dates, status, and shipping information",
            "order_items": "Line items for each order with quantities, prices, and discounts",
            "employees": "Employee records including departments, salaries, and hire dates"
        }
        return descriptions.get(table_name, f"{table_name.replace('_', ' ').title()} data")

    def _get_column_description(self, table_name: str, column_name: str) -> str:
        """Get business description for column."""
        column_descriptions = {
            "customer_segment": "Customer tier: VIP, Regular, or New",
            "order_status": "Current order state: Pending, Shipped, Delivered, Cancelled",
            "payment_method": "Payment type: Credit Card, PayPal, Bank Transfer",
            "unit_price": "Selling price per unit",
            "cost_price": "Cost basis per unit",
            "discount_percent": "Discount applied as percentage (0-100)",
            "revenue": "Total revenue (quantity * unit_price * (1 - discount/100))",
            "profit": "Gross profit (revenue - cost)",
            "registration_date": "Date customer registered",
            "order_date": "Date order was placed",
            "ship_date": "Date order was shipped",
            "delivery_date": "Date order was delivered"
        }
        return column_descriptions.get(
            column_name,
            f"{column_name.replace('_', ' ').title()}"
        )

    def _get_business_context(self, table_name: str) -> str:
        """Get business context for table."""
        contexts = {
            "customers": "Use for customer analytics, segmentation, and demographic analysis",
            "products": "Use for product performance, inventory analysis, and pricing strategies",
            "orders": "Use for order trends, fulfillment metrics, and shipping analysis",
            "order_items": "Use for revenue analysis, product sales, and transaction details",
            "employees": "Use for HR analytics, salary analysis, and department metrics"
        }
        return contexts.get(table_name, "General business data")

    def _get_column_usage(self, table_name: str, column_name: str) -> str:
        """Get usage context for column."""
        if "date" in column_name.lower():
            return "Use for time-based analysis, trends, and filtering by period"
        elif "price" in column_name.lower() or "cost" in column_name.lower():
            return "Use for financial calculations, profitability analysis, and pricing"
        elif "id" in column_name.lower():
            return "Use for joining tables and uniquely identifying records"
        elif "status" in column_name.lower():
            return "Use for filtering and grouping by state or condition"
        elif "name" in column_name.lower():
            return "Use for display, search, and identification"
        return "General purpose column"

    def _get_primary_key(self, columns: List[Dict[str, Any]]) -> str:
        """Extract primary key column name."""
        for col in columns:
            if col.get("primary_key") or "_id" in col["name"]:
                return col["name"]
        return "unknown"

    def _get_foreign_keys(self, table_info: Dict[str, Any]) -> str:
        """Extract foreign key relationships."""
        # Simple heuristic: look for columns ending in _id
        if "columns" not in table_info:
            return "none"

        fk_columns = [
            col["name"] for col in table_info["columns"]
            if col["name"].endswith("_id") and not col.get("primary_key")
        ]
        return ", ".join(fk_columns) if fk_columns else "none"

    def _get_sample_values(self, table_name: str, column_name: str) -> str:
        """Get sample values for column (mock data for now)."""
        # In production, this would query actual data
        samples = {
            "customer_segment": "VIP, Regular, New",
            "order_status": "Pending, Shipped, Delivered, Cancelled",
            "payment_method": "Credit Card, PayPal, Bank Transfer",
            "category": "Electronics, Clothing, Home & Garden, Sports, Books",
            "city": "New York, Los Angeles, Chicago, Houston, Phoenix"
        }
        return samples.get(column_name, "various values")

    def embed_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Generate embeddings for documents.

        Args:
            documents: List of documents with text and metadata

        Returns:
            Documents with added embedding vectors
        """
        texts = [doc["text"] for doc in documents]

        logger.info(f"Generating embeddings for {len(texts)} documents...")
        embeddings = self.model.encode(texts, show_progress_bar=True)

        for doc, embedding in zip(documents, embeddings):
            doc["embedding"] = embedding.tolist()

        logger.info("Embeddings generated successfully")
        return documents

    def embed_query(self, query: str) -> List[float]:
        """
        Generate embedding for a query string.

        Args:
            query: Query text

        Returns:
            Embedding vector
        """
        return self.model.encode(query).tolist()

    def save_embeddings(self, documents: List[Dict[str, Any]], filepath: str):
        """Save embedded documents to JSON file."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        with open(filepath, 'w') as f:
            json.dump(documents, f, indent=2)

        logger.info(f"Saved {len(documents)} embedded documents to {filepath}")

    def load_embeddings(self, filepath: str) -> List[Dict[str, Any]]:
        """Load embedded documents from JSON file."""
        if not os.path.exists(filepath):
            logger.warning(f"Embeddings file not found: {filepath}")
            return []

        with open(filepath, 'r') as f:
            documents = json.load(f)

        logger.info(f"Loaded {len(documents)} embedded documents from {filepath}")
        return documents


# Global instance
schema_embeddings = SchemaEmbeddings()

