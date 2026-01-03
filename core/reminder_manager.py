"""
core/reminder_manager.py
SQLite-based Reminder Management System
Handles storage, retrieval, and status management of reminders
"""

import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Callable, Any

# Database path
DB_DIR = Path(__file__).parent.parent / "data"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "reminders.db"

# Retry configuration
MAX_RETRIES = 5
RETRY_DELAY = 0.2  # 200ms between retries


class ReminderManager:
    """Manages reminders in SQLite database"""
    
    def __init__(self):
        """Initialize database connection"""
        self.init_db()
    
    def _retry_db_operation(self, operation: Callable[[], Any], operation_name: str) -> Any:
        """
        Retry database operation on locking errors
        
        Args:
            operation: Function that performs the database operation
            operation_name: Name of operation for error logging
            
        Returns:
            Result of the operation
            
        Raises:
            Exception: If operation fails after max retries (non-locking errors)
            sqlite3.OperationalError: If database remains locked after max retries
        """
        last_error = None
        
        for attempt in range(MAX_RETRIES):
            try:
                return operation()
            except sqlite3.OperationalError as e:
                error_msg = str(e).lower()
                if "database is locked" in error_msg or "database locked" in error_msg:
                    last_error = e
                    if attempt < MAX_RETRIES - 1:
                        # Wait before retrying (exponential backoff: 0.2s, 0.2s, 0.2s, 0.2s, 0.2s)
                        time.sleep(RETRY_DELAY)
                        continue
                    else:
                        # Max retries reached
                        print(f"[ERROR] Database locked after {MAX_RETRIES} attempts for {operation_name}")
                        raise
                else:
                    # Other OperationalError (not locking) - don't retry
                    print(f"[ERROR] Database error in {operation_name}: {e}")
                    raise
            except Exception as e:
                # Non-locking errors - don't retry
                print(f"[ERROR] Error in {operation_name}: {e}")
                raise
        
        # Should never reach here, but handle gracefully
        if last_error:
            raise last_error
        raise Exception(f"Operation {operation_name} failed after {MAX_RETRIES} attempts")
    
    def init_db(self):
        """Create reminders table if it doesn't exist"""
        def _init_operation():
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    remind_time DATETIME NOT NULL,
                    created_time DATETIME NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending'
                )
            """)
            
            # Create index for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_remind_time_status 
                ON reminders(remind_time, status)
            """)
            
            conn.commit()
            conn.close()
            return True
        
        try:
            self._retry_db_operation(_init_operation, "init_db")
            print(f"[OK] Reminder database initialized at {DB_PATH}")
        except Exception as e:
            print(f"[ERROR] Database initialization error: {e}")
            raise
    
    def add_reminder(self, text: str, remind_time: datetime) -> int:
        """
        Add a new reminder to database
        
        Args:
            text: Reminder text/description
            remind_time: When to remind (datetime object)
            
        Returns:
            reminder_id (int)
        """
        def _add_operation():
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            
            created_time = datetime.now()
            
            cursor.execute("""
                INSERT INTO reminders (text, remind_time, created_time, status)
                VALUES (?, ?, ?, 'pending')
            """, (text, remind_time.isoformat(), created_time.isoformat()))
            
            reminder_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return reminder_id
        
        try:
            reminder_id = self._retry_db_operation(_add_operation, "add_reminder")
            print(f"[OK] Reminder added: ID={reminder_id}, Text='{text}', Time={remind_time}")
            return reminder_id
        except Exception as e:
            print(f"[ERROR] Error adding reminder after retries: {e}")
            raise
    
    def get_today_reminders(self) -> List[Dict]:
        """
        Get all reminders scheduled for today
        
        Returns:
            List of reminder dicts with keys: id, text, remind_time, status
        """
        def _get_operation():
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = today_start + timedelta(days=1)
            
            cursor.execute("""
                SELECT id, text, remind_time, status
                FROM reminders
                WHERE remind_time >= ? AND remind_time < ? AND status = 'pending'
                ORDER BY remind_time ASC
            """, (today_start.isoformat(), today_end.isoformat()))
            
            rows = cursor.fetchall()
            conn.close()
            
            reminders = []
            for row in rows:
                reminders.append({
                    'id': row[0],
                    'text': row[1],
                    'remind_time': datetime.fromisoformat(row[2]),
                    'status': row[3]
                })
            
            return reminders
        
        try:
            return self._retry_db_operation(_get_operation, "get_today_reminders")
        except Exception as e:
            print(f"[ERROR] Error fetching today's reminders after retries: {e}")
            return []
    
    def get_due_reminders(self) -> List[Dict]:
        """
        Get all reminders that are due (time <= now) and still pending
        
        Returns:
            List of reminder dicts
        """
        def _get_operation():
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            
            now = datetime.now()
            
            cursor.execute("""
                SELECT id, text, remind_time, status
                FROM reminders
                WHERE remind_time <= ? AND status = 'pending'
                ORDER BY remind_time ASC
            """, (now.isoformat(),))
            
            rows = cursor.fetchall()
            conn.close()
            
            reminders = []
            for row in rows:
                reminders.append({
                    'id': row[0],
                    'text': row[1],
                    'remind_time': datetime.fromisoformat(row[2]),
                    'status': row[3]
                })
            
            return reminders
        
        try:
            return self._retry_db_operation(_get_operation, "get_due_reminders")
        except Exception as e:
            print(f"[ERROR] Error fetching due reminders after retries: {e}")
            return []
    
    def mark_done(self, reminder_id: int) -> bool:
        """
        Mark a reminder as done
        
        Args:
            reminder_id: ID of reminder to mark as done
            
        Returns:
            True if successful, False otherwise
        """
        def _mark_operation():
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE reminders
                SET status = 'done'
                WHERE id = ?
            """, (reminder_id,))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
        
        try:
            success = self._retry_db_operation(_mark_operation, "mark_done")
            if success:
                print(f"[OK] Reminder {reminder_id} marked as done")
            else:
                print(f"[ERROR] Reminder {reminder_id} not found")
            return success
        except Exception as e:
            print(f"[ERROR] Error marking reminder as done after retries: {e}")
            return False
    
    def get_all_pending(self) -> List[Dict]:
        """Get all pending reminders (for debugging/admin)"""
        def _get_operation():
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, text, remind_time, status
                FROM reminders
                WHERE status = 'pending'
                ORDER BY remind_time ASC
            """)
            
            rows = cursor.fetchall()
            conn.close()
            
            reminders = []
            for row in rows:
                reminders.append({
                    'id': row[0],
                    'text': row[1],
                    'remind_time': datetime.fromisoformat(row[2]),
                    'status': row[3]
                })
            
            return reminders
        
        try:
            return self._retry_db_operation(_get_operation, "get_all_pending")
        except Exception as e:
            print(f"[ERROR] Error fetching pending reminders after retries: {e}")
            return []


# Global instance
_reminder_manager = None

def get_reminder_manager() -> ReminderManager:
    """Get or create global ReminderManager instance"""
    global _reminder_manager
    if _reminder_manager is None:
        _reminder_manager = ReminderManager()
    return _reminder_manager

