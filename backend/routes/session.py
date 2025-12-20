"""
Session Management Routes
Handles conversation sessions and history management.
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from loguru import logger
import os
import json
from datetime import datetime

router = APIRouter(prefix="/api", tags=["Session"])

# Session storage directory
SESSION_DIR = "./data/memory"
os.makedirs(SESSION_DIR, exist_ok=True)


class SessionResponse(BaseModel):
    """Response model for session operations."""
    success: bool
    message: str
    session_id: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class SessionHistory(BaseModel):
    """Session history model."""
    session_id: str
    created_at: str
    last_active: str
    query_count: int
    queries: List[Dict[str, Any]]


def get_session_file(session_id: str) -> str:
    """Get the file path for a session."""
    return os.path.join(SESSION_DIR, f"{session_id}.json")


def load_session(session_id: str) -> Optional[Dict[str, Any]]:
    """Load session data from file."""
    session_file = get_session_file(session_id)
    if os.path.exists(session_file):
        try:
            with open(session_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading session {session_id}: {e}")
            return None
    return None


def save_session(session_id: str, data: Dict[str, Any]) -> bool:
    """Save session data to file."""
    session_file = get_session_file(session_id)
    try:
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        logger.error(f"Error saving session {session_id}: {e}")
        return False


def delete_session_file(session_id: str) -> bool:
    """Delete session file."""
    session_file = get_session_file(session_id)
    try:
        if os.path.exists(session_file):
            os.remove(session_file)
            return True
        return False
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {e}")
        return False


@router.get("/session/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """
    Get session details and history.

    Args:
        session_id: Session identifier

    Returns:
        Session data including conversation history
    """
    try:
        session_data = load_session(session_id)

        if not session_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )

        return SessionResponse(
            success=True,
            message="Session retrieved successfully",
            session_id=session_id,
            data=session_data
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving session {session_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve session: {str(e)}"
        )


@router.delete("/session/{session_id}", response_model=SessionResponse)
async def clear_session(session_id: str):
    """
    Clear conversation history for a session.

    Args:
        session_id: Session identifier

    Returns:
        Success confirmation
    """
    try:
        # Check if session exists
        session_data = load_session(session_id)

        if not session_data:
            # Session doesn't exist, but that's okay for delete
            logger.info(f"Session {session_id} not found, nothing to delete")
            return SessionResponse(
                success=True,
                message=f"Session {session_id} does not exist (already cleared)",
                session_id=session_id
            )

        # Delete the session file
        deleted = delete_session_file(session_id)

        if deleted:
            logger.info(f"Session {session_id} cleared successfully")
            return SessionResponse(
                success=True,
                message=f"Session {session_id} cleared successfully",
                session_id=session_id
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to clear session {session_id}"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error clearing session {session_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear session: {str(e)}"
        )


@router.get("/sessions", response_model=SessionResponse)
async def list_sessions():
    """
    List all active sessions.

    Returns:
        List of session IDs and metadata
    """
    try:
        sessions = []

        # Scan session directory
        if os.path.exists(SESSION_DIR):
            for filename in os.listdir(SESSION_DIR):
                if filename.endswith('.json'):
                    session_id = filename[:-5]  # Remove .json extension
                    session_data = load_session(session_id)

                    if session_data:
                        sessions.append({
                            "session_id": session_id,
                            "created_at": session_data.get("created_at"),
                            "last_active": session_data.get("last_active"),
                            "query_count": len(session_data.get("history", []))
                        })

        return SessionResponse(
            success=True,
            message=f"Found {len(sessions)} active sessions",
            data={"sessions": sessions, "count": len(sessions)}
        )

    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list sessions: {str(e)}"
        )


@router.delete("/sessions", response_model=SessionResponse)
async def clear_all_sessions():
    """
    Clear all conversation sessions.

    Returns:
        Success confirmation with count of cleared sessions
    """
    try:
        cleared_count = 0

        # Scan session directory
        if os.path.exists(SESSION_DIR):
            for filename in os.listdir(SESSION_DIR):
                if filename.endswith('.json'):
                    session_id = filename[:-5]
                    if delete_session_file(session_id):
                        cleared_count += 1

        logger.info(f"Cleared {cleared_count} sessions")
        return SessionResponse(
            success=True,
            message=f"Cleared {cleared_count} sessions successfully",
            data={"cleared_count": cleared_count}
        )

    except Exception as e:
        logger.error(f"Error clearing all sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear sessions: {str(e)}"
        )


@router.post("/session/{session_id}/export", response_model=SessionResponse)
async def export_session(session_id: str):
    """
    Export session history as JSON.

    Args:
        session_id: Session identifier

    Returns:
        Session history in exportable format
    """
    try:
        session_data = load_session(session_id)

        if not session_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )

        # Create exportable format
        export_data = {
            "session_id": session_id,
            "exported_at": datetime.now().isoformat(),
            "session_data": session_data
        }

        return SessionResponse(
            success=True,
            message="Session exported successfully",
            session_id=session_id,
            data=export_data
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting session {session_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export session: {str(e)}"
        )

