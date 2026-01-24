"""
VARIX Session Management System
Per-user session isolation and request-level context tracking
"""

import uuid
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from dataclasses import dataclass, field
from utils.logging_system import get_logger, ErrorCategory


@dataclass
class Session:
    """Session data container"""
    session_id: str
    user_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    context: Dict[str, Any] = field(default_factory=dict)
    mode: str = "general"
    memory_isolated: bool = True
    
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = datetime.now()
    
    def is_expired(self, timeout_minutes: int = 60) -> bool:
        """Check if session has expired"""
        return (datetime.now() - self.last_activity).total_seconds() > (timeout_minutes * 60)


class SessionManager:
    """
    Manages user sessions with isolation
    Features:
    - Per-user memory isolation
    - Request-level context tracking
    - Thread-safe session storage
    - Automatic session cleanup
    """
    
    def __init__(self, session_timeout_minutes: int = 60):
        """
        Initialize session manager
        
        Args:
            session_timeout_minutes: Minutes before session expires
        """
        self.sessions: Dict[str, Session] = {}
        self._lock = threading.Lock()
        self.session_timeout = session_timeout_minutes
        self.logger = get_logger("session_manager")
        
        # Start cleanup thread
        self._cleanup_thread = threading.Thread(target=self._cleanup_expired_sessions, daemon=True)
        self._cleanup_thread.start()
    
    def create_session(self, user_id: Optional[str] = None) -> str:
        """
        Create a new session
        
        Args:
            user_id: Optional user identifier
            
        Returns:
            Session ID
        """
        session_id = str(uuid.uuid4())
        session = Session(session_id=session_id, user_id=user_id)
        
        with self._lock:
            self.sessions[session_id] = session
        
        self.logger.info(f"Session created: {session_id}", user_id=user_id, session_id=session_id)
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """
        Get session by ID
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session object or None if not found/expired
        """
        with self._lock:
            session = self.sessions.get(session_id)
            
            if session is None:
                return None
            
            # Check if expired
            if session.is_expired(self.session_timeout):
                del self.sessions[session_id]
                self.logger.info(f"Session expired: {session_id}", session_id=session_id)
                return None
            
            session.update_activity()
            return session
    
    def update_session_context(self, session_id: str, key: str, value: Any):
        """
        Update session context
        
        Args:
            session_id: Session identifier
            key: Context key
            value: Context value
        """
        with self._lock:
            session = self.sessions.get(session_id)
            if session:
                session.context[key] = value
                session.update_activity()
    
    def get_session_context(self, session_id: str, key: str, default: Any = None) -> Any:
        """
        Get session context value
        
        Args:
            session_id: Session identifier
            key: Context key
            default: Default value if key not found
            
        Returns:
            Context value or default
        """
        with self._lock:
            session = self.sessions.get(session_id)
            if session:
                session.update_activity()
                return session.context.get(key, default)
            return default
    
    def set_session_mode(self, session_id: str, mode: str):
        """
        Set current mode for session
        
        Args:
            session_id: Session identifier
            mode: Mode name
        """
        with self._lock:
            session = self.sessions.get(session_id)
            if session:
                session.mode = mode
                session.update_activity()
    
    def get_session_mode(self, session_id: str) -> str:
        """
        Get current mode for session
        
        Args:
            session_id: Session identifier
            
        Returns:
            Mode name or "general" as default
        """
        with self._lock:
            session = self.sessions.get(session_id)
            if session:
                session.update_activity()
                return session.mode
            return "general"
    
    def delete_session(self, session_id: str):
        """
        Delete a session
        
        Args:
            session_id: Session identifier
        """
        with self._lock:
            if session_id in self.sessions:
                del self.sessions[session_id]
                self.logger.info(f"Session deleted: {session_id}", session_id=session_id)
    
    def _cleanup_expired_sessions(self):
        """Background thread to clean up expired sessions"""
        while True:
            try:
                time.sleep(300)  # Check every 5 minutes
                with self._lock:
                    expired = [
                        sid for sid, session in self.sessions.items()
                        if session.is_expired(self.session_timeout)
                    ]
                    for sid in expired:
                        del self.sessions[sid]
                        self.logger.debug(f"Cleaned up expired session: {sid}", session_id=sid)
            except Exception as e:
                self.logger.error(
                    "Error cleaning up sessions",
                    error_category=ErrorCategory.SYSTEM,
                    exc_info=e
                )
    
    def get_user_sessions(self, user_id: str) -> list[str]:
        """
        Get all active sessions for a user
        
        Args:
            user_id: User identifier
            
        Returns:
            List of session IDs
        """
        with self._lock:
            return [
                sid for sid, session in self.sessions.items()
                if session.user_id == user_id and not session.is_expired(self.session_timeout)
            ]


# Global session manager instance
_session_manager = None

def get_session_manager() -> SessionManager:
    """Get or create global SessionManager instance"""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager


# Request context for thread-local storage
_request_context = threading.local()

def set_request_context(session_id: Optional[str] = None, user_id: Optional[str] = None, 
                       request_id: Optional[str] = None):
    """
    Set request-level context (thread-local)
    
    Args:
        session_id: Current session ID
        user_id: Current user ID
        request_id: Current request ID
    """
    _request_context.session_id = session_id
    _request_context.user_id = user_id
    _request_context.request_id = request_id or str(uuid.uuid4())


def get_request_context() -> Dict[str, Optional[str]]:
    """
    Get current request context
    
    Returns:
        Dictionary with session_id, user_id, request_id
    """
    return {
        "session_id": getattr(_request_context, 'session_id', None),
        "user_id": getattr(_request_context, 'user_id', None),
        "request_id": getattr(_request_context, 'request_id', None)
    }
