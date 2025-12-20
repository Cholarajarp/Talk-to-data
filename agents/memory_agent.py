"""
Memory Agent - Manages conversation context and history.

Responsibilities:
- Store conversation history
- Retrieve relevant past interactions
- Handle follow-up questions with context
- Maintain session state
"""
from typing import Dict, Any, List, Optional
from loguru import logger
from datetime import datetime
import json
import os


class MemoryAgent:
    """
    Agent for managing conversation memory and context.

    Features:
    - Session-based conversation history
    - Context retrieval for follow-ups
    - Memory persistence
    - Smart context summarization
    """

    def __init__(self, persist_directory: str = "./data/memory"):
        """
        Initialize Memory Agent.

        Args:
            persist_directory: Directory to persist conversation history
        """
        self.persist_directory = persist_directory
        self.sessions = {}  # session_id -> conversation history
        self.current_session = None

        os.makedirs(persist_directory, exist_ok=True)

        logger.info("Memory Agent initialized")

    def create_session(self, session_id: Optional[str] = None) -> str:
        """
        Create a new conversation session.

        Args:
            session_id: Optional session ID, generated if not provided

        Returns:
            Session ID
        """
        if session_id is None:
            session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        self.sessions[session_id] = {
            "id": session_id,
            "created_at": datetime.now().isoformat(),
            "messages": [],
            "context": {},
            "last_query": None,
            "last_results": None
        }

        self.current_session = session_id
        logger.info(f"Created session: {session_id}")

        return session_id

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Add message to conversation history.

        Args:
            session_id: Session identifier
            role: Message role (user/assistant/system)
            content: Message content
            metadata: Optional metadata (SQL, results, etc.)
        """
        if session_id not in self.sessions:
            self.create_session(session_id)

        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }

        self.sessions[session_id]["messages"].append(message)

        # Update context
        if role == "user":
            self.sessions[session_id]["context"]["last_user_message"] = content

        logger.debug(f"Added {role} message to session {session_id}")

    def get_conversation_history(
        self,
        session_id: str,
        max_messages: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get conversation history for a session.

        Args:
            session_id: Session identifier
            max_messages: Optional limit on number of messages

        Returns:
            List of messages
        """
        if session_id not in self.sessions:
            logger.warning(f"Session {session_id} not found")
            return []

        messages = self.sessions[session_id]["messages"]

        if max_messages:
            return messages[-max_messages:]

        return messages

    def get_context(self, session_id: str) -> Dict[str, Any]:
        """
        Get current context for a session.

        Args:
            session_id: Session identifier

        Returns:
            Context dictionary
        """
        if session_id not in self.sessions:
            return {}

        return self.sessions[session_id]["context"]

    def update_context(
        self,
        session_id: str,
        key: str,
        value: Any
    ):
        """
        Update session context.

        Args:
            session_id: Session identifier
            key: Context key
            value: Context value
        """
        if session_id not in self.sessions:
            self.create_session(session_id)

        self.sessions[session_id]["context"][key] = value
        logger.debug(f"Updated context {key} for session {session_id}")

    def set_last_query(
        self,
        session_id: str,
        query: str,
        sql: str,
        results: List[Dict[str, Any]]
    ):
        """
        Store last query and results for follow-up context.

        Args:
            session_id: Session identifier
            query: Natural language query
            sql: Generated SQL
            results: Query results
        """
        if session_id not in self.sessions:
            self.create_session(session_id)

        self.sessions[session_id]["last_query"] = {
            "query": query,
            "sql": sql,
            "results": results,
            "timestamp": datetime.now().isoformat()
        }

        logger.debug(f"Stored last query for session {session_id}")

    def get_last_query(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get last query from session.

        Args:
            session_id: Session identifier

        Returns:
            Last query info or None
        """
        if session_id not in self.sessions:
            return None

        return self.sessions[session_id].get("last_query")

    def is_follow_up(
        self,
        session_id: str,
        current_question: str
    ) -> bool:
        """
        Determine if current question is a follow-up.

        Args:
            session_id: Session identifier
            current_question: Current user question

        Returns:
            True if this appears to be a follow-up question
        """
        if session_id not in self.sessions:
            return False

        question_lower = current_question.lower()

        # Follow-up indicators
        follow_up_phrases = [
            "also", "now", "what about", "how about", "and",
            "too", "as well", "additionally", "furthermore",
            "break", "segment", "filter", "exclude", "include",
            "for", "by", "with", "without"
        ]

        # Check if question is very short (likely referring to context)
        if len(current_question.split()) < 5:
            return True

        # Check for follow-up phrases at start
        for phrase in follow_up_phrases:
            if question_lower.startswith(phrase):
                return True

        # Check if references previous results implicitly
        context_words = ["this", "that", "these", "those", "it", "them"]
        starts_with_context = any(
            question_lower.startswith(word) for word in context_words
        )

        return starts_with_context

    def get_relevant_context(
        self,
        session_id: str,
        current_question: str
    ) -> Dict[str, Any]:
        """
        Get relevant context for answering current question.

        Args:
            session_id: Session identifier
            current_question: Current question

        Returns:
            Relevant context information
        """
        if session_id not in self.sessions:
            return {"has_context": False}

        session = self.sessions[session_id]
        context = {
            "has_context": True,
            "is_follow_up": self.is_follow_up(session_id, current_question),
            "last_query": session.get("last_query"),
            "recent_messages": session["messages"][-5:],  # Last 5 messages
            "session_context": session["context"]
        }

        return context

    def summarize_conversation(self, session_id: str) -> str:
        """
        Generate summary of conversation so far.

        Args:
            session_id: Session identifier

        Returns:
            Conversation summary
        """
        if session_id not in self.sessions:
            return "No conversation history"

        messages = self.sessions[session_id]["messages"]

        if not messages:
            return "No messages in conversation"

        # Simple summary: count of messages and topics
        user_messages = [m for m in messages if m["role"] == "user"]

        summary = f"Conversation with {len(user_messages)} user questions. "

        if user_messages:
            summary += f"Topics: {', '.join([m['content'][:50] + '...' for m in user_messages[:3]])}"

        return summary

    def clear_session(self, session_id: str):
        """
        Clear session history.

        Args:
            session_id: Session identifier
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Cleared session: {session_id}")

    def save_session(self, session_id: str):
        """
        Persist session to disk.

        Args:
            session_id: Session identifier
        """
        if session_id not in self.sessions:
            logger.warning(f"Session {session_id} not found for saving")
            return

        file_path = os.path.join(self.persist_directory, f"{session_id}.json")

        try:
            with open(file_path, 'w') as f:
                json.dump(self.sessions[session_id], f, indent=2)
            logger.info(f"Saved session {session_id} to {file_path}")
        except Exception as e:
            logger.error(f"Error saving session: {e}")

    def load_session(self, session_id: str) -> bool:
        """
        Load session from disk.

        Args:
            session_id: Session identifier

        Returns:
            True if loaded successfully
        """
        file_path = os.path.join(self.persist_directory, f"{session_id}.json")

        if not os.path.exists(file_path):
            logger.warning(f"Session file not found: {file_path}")
            return False

        try:
            with open(file_path, 'r') as f:
                self.sessions[session_id] = json.load(f)
            logger.info(f"Loaded session {session_id} from {file_path}")
            return True
        except Exception as e:
            logger.error(f"Error loading session: {e}")
            return False

    def list_sessions(self) -> List[str]:
        """
        List all available sessions.

        Returns:
            List of session IDs
        """
        # Get from memory
        session_ids = list(self.sessions.keys())

        # Add from disk
        try:
            for filename in os.listdir(self.persist_directory):
                if filename.endswith('.json'):
                    session_id = filename[:-5]  # Remove .json
                    if session_id not in session_ids:
                        session_ids.append(session_id)
        except Exception as e:
            logger.error(f"Error listing sessions: {e}")

        return session_ids

    def get_session_info(self, session_id: str) -> Dict[str, Any]:
        """
        Get session information.

        Args:
            session_id: Session identifier

        Returns:
            Session info
        """
        if session_id not in self.sessions:
            # Try to load from disk
            if not self.load_session(session_id):
                return {"error": "Session not found"}

        session = self.sessions[session_id]

        return {
            "id": session["id"],
            "created_at": session["created_at"],
            "message_count": len(session["messages"]),
            "has_last_query": session.get("last_query") is not None,
            "context_keys": list(session["context"].keys())
        }


# Global instance
memory_agent = None


def get_memory_agent() -> MemoryAgent:
    """Get or create memory agent singleton."""
    global memory_agent
    if memory_agent is None:
        memory_agent = MemoryAgent()
    return memory_agent

