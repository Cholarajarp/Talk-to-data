"""
Vector Store Manager for RAG-based schema retrieval.

Supports FAISS and ChromaDB for semantic search of database schema.
"""
from typing import List, Dict, Any, Optional, Literal
from loguru import logger
import numpy as np
import os

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("FAISS not available")

try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    logger.warning("ChromaDB not available")


class VectorStore:
    """
    Vector store for semantic search of database schema.
    Supports both FAISS (fast, in-memory) and ChromaDB (persistent, feature-rich).
    """

    def __init__(
        self,
        store_type: Literal["faiss", "chroma"] = "faiss",
        persist_directory: str = "./data/vector_store"
    ):
        """
        Initialize vector store.

        Args:
            store_type: Type of vector store (faiss or chroma)
            persist_directory: Directory for persisting data
        """
        self.store_type = store_type
        self.persist_directory = persist_directory
        self.documents = []
        self.index = None
        self.dimension = None

        os.makedirs(persist_directory, exist_ok=True)

        if store_type == "faiss":
            if not FAISS_AVAILABLE:
                raise ImportError("FAISS not available. Install with: pip install faiss-cpu")
            self._init_faiss()
        elif store_type == "chroma":
            if not CHROMA_AVAILABLE:
                raise ImportError("ChromaDB not available. Install with: pip install chromadb")
            self._init_chroma()
        else:
            raise ValueError(f"Unknown store type: {store_type}")

        logger.info(f"Vector store initialized: {store_type}")

    def _init_faiss(self):
        """Initialize FAISS index."""
        self.index = None  # Will be created when documents are added

    def _init_chroma(self):
        """Initialize ChromaDB client."""
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="schema_embeddings",
            metadata={"description": "Database schema embeddings for RAG"}
        )

    def add_documents(self, documents: List[Dict[str, Any]]):
        """
        Add documents with embeddings to vector store.

        Args:
            documents: List of dicts with 'text', 'embedding', and 'metadata'
        """
        if not documents:
            logger.warning("No documents to add")
            return

        self.documents = documents

        if self.store_type == "faiss":
            self._add_to_faiss(documents)
        else:
            self._add_to_chroma(documents)

        logger.info(f"Added {len(documents)} documents to {self.store_type} vector store")

    def _add_to_faiss(self, documents: List[Dict[str, Any]]):
        """Add documents to FAISS index."""
        # Extract embeddings
        embeddings = np.array([doc["embedding"] for doc in documents]).astype('float32')

        # Get dimension
        self.dimension = embeddings.shape[1]

        # Create FAISS index (Inner Product for cosine similarity with normalized vectors)
        self.index = faiss.IndexFlatIP(self.dimension)

        # Normalize vectors for cosine similarity
        faiss.normalize_L2(embeddings)

        # Add to index
        self.index.add(embeddings)

        logger.info(f"FAISS index created with dimension {self.dimension}")

    def _add_to_chroma(self, documents: List[Dict[str, Any]]):
        """Add documents to ChromaDB collection."""
        # Clear existing data
        try:
            self.collection.delete(where={})
        except:
            pass

        # Prepare data
        ids = [f"doc_{i}" for i in range(len(documents))]
        embeddings = [doc["embedding"] for doc in documents]
        texts = [doc["text"] for doc in documents]
        metadatas = [doc["metadata"] for doc in documents]

        # Add to collection
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

        logger.info(f"Added {len(documents)} documents to ChromaDB")

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents.

        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            filter_metadata: Optional metadata filters

        Returns:
            List of documents with similarity scores
        """
        if self.store_type == "faiss":
            return self._search_faiss(query_embedding, top_k)
        else:
            return self._search_chroma(query_embedding, top_k, filter_metadata)

    def _search_faiss(
        self,
        query_embedding: List[float],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """Search FAISS index."""
        if self.index is None:
            logger.warning("FAISS index not initialized")
            return []

        # Convert to numpy and normalize
        query_vec = np.array([query_embedding]).astype('float32')
        faiss.normalize_L2(query_vec)

        # Search
        scores, indices = self.index.search(query_vec, top_k)

        # Build results
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.documents):
                doc = self.documents[idx].copy()
                doc["similarity_score"] = float(score)
                results.append(doc)

        return results

    def _search_chroma(
        self,
        query_embedding: List[float],
        top_k: int,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search ChromaDB collection."""
        # Build where clause
        where = filter_metadata if filter_metadata else None

        # Query
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where
        )

        # Format results
        formatted_results = []
        if results and results['documents']:
            for i in range(len(results['documents'][0])):
                doc = {
                    "text": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "similarity_score": 1 - results['distances'][0][i]  # Convert distance to similarity
                }
                formatted_results.append(doc)

        return formatted_results

    def search_by_table(
        self,
        query_embedding: List[float],
        table_name: str,
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Search for documents related to a specific table.

        Args:
            query_embedding: Query vector
            table_name: Name of table to filter by
            top_k: Number of results

        Returns:
            Filtered search results
        """
        if self.store_type == "chroma":
            return self.search(
                query_embedding,
                top_k,
                filter_metadata={"table_name": table_name}
            )
        else:
            # FAISS: filter manually
            all_results = self.search(query_embedding, top_k * 3)
            filtered = [
                r for r in all_results
                if r.get("metadata", {}).get("table_name") == table_name
            ]
            return filtered[:top_k]

    def get_all_tables(self) -> List[str]:
        """Get list of all table names in the store."""
        tables = set()
        for doc in self.documents:
            table_name = doc.get("metadata", {}).get("table_name")
            if table_name:
                tables.add(table_name)
        return sorted(list(tables))

    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """
        Get comprehensive information about a table.

        Args:
            table_name: Name of table

        Returns:
            Dict with table description, columns, and context
        """
        table_docs = [
            doc for doc in self.documents
            if doc.get("metadata", {}).get("table_name") == table_name
        ]

        if not table_docs:
            return {"error": f"Table {table_name} not found"}

        # Separate table-level and column-level docs
        table_doc = next(
            (d for d in table_docs if d.get("metadata", {}).get("type") == "table"),
            None
        )
        column_docs = [
            d for d in table_docs
            if d.get("metadata", {}).get("type") == "column"
        ]

        return {
            "table_name": table_name,
            "description": table_doc["text"] if table_doc else "No description",
            "columns": [
                {
                    "name": d["metadata"]["column_name"],
                    "type": d["metadata"]["data_type"],
                    "description": d["text"]
                }
                for d in column_docs
            ]
        }

    def save(self):
        """Save vector store to disk."""
        if self.store_type == "faiss" and self.index is not None:
            index_path = os.path.join(self.persist_directory, "faiss_index.bin")
            faiss.write_index(self.index, index_path)
            logger.info(f"FAISS index saved to {index_path}")
        # ChromaDB auto-persists

    def load(self):
        """Load vector store from disk."""
        if self.store_type == "faiss":
            index_path = os.path.join(self.persist_directory, "faiss_index.bin")
            if os.path.exists(index_path):
                self.index = faiss.read_index(index_path)
                self.dimension = self.index.d
                logger.info(f"FAISS index loaded from {index_path}")
            else:
                logger.warning(f"FAISS index file not found: {index_path}")
        # ChromaDB auto-loads


# Global instance (default to FAISS for speed)
vector_store = VectorStore(store_type="faiss")

