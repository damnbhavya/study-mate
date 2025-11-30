# session management functionality

import uuid
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from utils.simple_logger import study_logger


@dataclass
class SessionData:
    session_id: str
    user_id: str
    created_at: datetime
    last_accessed: datetime
    conversation_history: List[Dict[str, Any]]
    context: Dict[str, Any]
    agent_states: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "created_at": self.created_at.isoformat(),
            "last_accessed": self.last_accessed.isoformat(),
            "conversation_history": self.conversation_history,
            "context": self.context,
            "agent_states": self.agent_states
        }

    def is_expired(self, max_age_hours: int = 24) -> bool:
        """Check if session has expired."""
        return datetime.now() - self.last_accessed > timedelta(hours=max_age_hours)


class InMemorySessionService:
    """In-memory session service for managing user sessions."""

    def __init__(self, max_sessions: int = 100):
        self.sessions: Dict[str, SessionData] = {}
        self.user_sessions: Dict[str, List[str]] = {}  # user_id -> [session_ids]
        self.max_sessions = max_sessions
        self.callbacks: List[Callable[[SessionData], None]] = []

    def create_session(self, user_id: str, initial_context: Optional[Dict[str, Any]] = None) -> str:
        """
        Create a new session for a user.

        Args:
            user_id (str): User identifier
            initial_context (dict, optional): Initial session context

        Returns:
            str: New session ID
        """
        session_id = str(uuid.uuid4())

        session_data = SessionData(
            session_id=session_id,
            user_id=user_id,
            created_at=datetime.now(),
            last_accessed=datetime.now(),
            conversation_history=[],
            context=initial_context or {},
            agent_states={}
        )

        # Store session
        self.sessions[session_id] = session_data

        # Track user sessions
        if user_id not in self.user_sessions:
            self.user_sessions[user_id] = []
        self.user_sessions[user_id].append(session_id)

        # Cleanup old sessions if needed
        self._cleanup_old_sessions()

        study_logger.log_session_transition(session_id, "CREATED")

        return session_id

    def get_session(self, session_id: str) -> Optional[SessionData]:
        """
        Retrieve a session by ID.

        Args:
            session_id (str): Session identifier

        Returns:
            SessionData or None if not found
        """
        session = self.sessions.get(session_id)

        if session and not session.is_expired():
            # Update last accessed time
            session.last_accessed = datetime.now()
            return session
        elif session and session.is_expired():
            # Remove expired session
            self.remove_session(session_id)

        return None

    def update_session(self, session_id: str, **updates) -> bool:
        """
        Update session data.

        Args:
            session_id (str): Session identifier
            **updates: Key-value pairs to update

        Returns:
            bool: True if successful, False if session not found
        """
        session = self.get_session(session_id)
        if not session:
            return False

        # Update allowed fields
        for key, value in updates.items():
            if hasattr(session, key):
                setattr(session, key, value)

        session.last_accessed = datetime.now()

        # Trigger callbacks
        self._trigger_callbacks(session)

        study_logger.log_session_transition(session_id, "UPDATED")
        return True

    def add_message(self, session_id: str, message: Dict[str, Any]) -> bool:
        """
        Add a message to the conversation history.

        Args:
            session_id (str): Session identifier
            message (dict): Message to add

        Returns:
            bool: True if successful
        """
        session = self.get_session(session_id)
        if not session:
            return False

        # Add timestamp if not present
        if "timestamp" not in message:
            message["timestamp"] = datetime.now().isoformat()

        session.conversation_history.append(message)
        session.last_accessed = datetime.now()

        # Trigger callbacks
        self._trigger_callbacks(session)

        return True

    def update_context(self, session_id: str, context_updates: Dict[str, Any]) -> bool:
        """
        Update session context.

        Args:
            session_id (str): Session identifier
            context_updates (dict): Context updates to apply

        Returns:
            bool: True if successful
        """
        session = self.get_session(session_id)
        if not session:
            return False

        session.context.update(context_updates)
        session.last_accessed = datetime.now()

        # Trigger callbacks
        self._trigger_callbacks(session)

        return True

    def update_agent_state(self, session_id: str, agent_name: str, agent_state: Dict[str, Any]) -> bool:
        """
        Update agent state within session.

        Args:
            session_id (str): Session identifier
            agent_name (str): Name of the agent
            agent_state (dict): Agent state data

        Returns:
            bool: True if successful
        """
        session = self.get_session(session_id)
        if not session:
            return False

        session.agent_states[agent_name] = agent_state
        session.last_accessed = datetime.now()

        # Trigger callbacks
        self._trigger_callbacks(session)

        return True

    def remove_session(self, session_id: str) -> bool:
        """
        Remove a session.

        Args:
            session_id (str): Session identifier

        Returns:
            bool: True if successful
        """
        if session_id not in self.sessions:
            return False

        session = self.sessions[session_id]
        user_id = session.user_id

        # Remove from sessions
        del self.sessions[session_id]

        # Remove from user sessions
        if user_id in self.user_sessions:
            self.user_sessions[user_id] = [
                sid for sid in self.user_sessions[user_id] if sid != session_id
            ]

        study_logger.log_session_transition(session_id, "REMOVED")
        return True

    def get_user_sessions(self, user_id: str, active_only: bool = True) -> List[SessionData]:
        """
        Get all sessions for a user.

        Args:
            user_id (str): User identifier
            active_only (bool): Return only non-expired sessions

        Returns:
            List of SessionData objects
        """
        session_ids = self.user_sessions.get(user_id, [])
        sessions = []

        for session_id in session_ids:
            session = self.sessions.get(session_id)
            if session:
                if not active_only or not session.is_expired():
                    sessions.append(session)

        return sessions

    def add_callback(self, callback: Callable[[SessionData], None]) -> None:
        """
        Add a callback function to be called on session updates.

        Args:
            callback: Function to call with SessionData as argument
        """
        self.callbacks.append(callback)

    def _trigger_callbacks(self, session: SessionData) -> None:
        """Trigger all registered callbacks."""
        for callback in self.callbacks:
            try:
                callback(session)
            except Exception as e:
                study_logger.logger.error(f"Session callback failed: {e}")

    def _cleanup_old_sessions(self) -> None:
        """Remove expired sessions and enforce max session limit."""
        current_time = datetime.now()

        # Remove expired sessions
        expired_sessions = [
            session_id for session_id, session in self.sessions.items()
            if session.is_expired()
        ]

        for session_id in expired_sessions:
            self.remove_session(session_id)

        # Enforce max session limit
        if len(self.sessions) > self.max_sessions:
            # Remove oldest sessions
            sessions_by_age = sorted(
                self.sessions.items(),
                key=lambda x: x[1].last_accessed
            )

            sessions_to_remove = sessions_by_age[:len(self.sessions) - self.max_sessions]
            for session_id, _ in sessions_to_remove:
                self.remove_session(session_id)

    def get_session_stats(self) -> Dict[str, Any]:
        """Get session statistics."""
        active_sessions = [s for s in self.sessions.values() if not s.is_expired()]

        return {
            "total_sessions": len(self.sessions),
            "active_sessions": len(active_sessions),
            "total_users": len(self.user_sessions),
            "average_conversation_length": sum(
                len(s.conversation_history) for s in active_sessions
            ) / max(len(active_sessions), 1)
        }


# Global session service instance
session_service = InMemorySessionService()