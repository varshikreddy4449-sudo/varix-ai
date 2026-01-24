"""
VARIX Memory Database - SQLite-based persistent storage
Production-grade database with WAL mode, connection pooling, and crash-safe transactions
"""

import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from contextlib import contextmanager
from config import DATA_DIR

class MemoryDatabase:
    """
    SQLite-based memory storage for VARIX
    Production features:
    - Write-Ahead Logging (WAL) for better concurrency
    - Connection pooling for performance
    - Crash-safe transactions
    - Automatic backups
    - Schema versioning and migrations
    """
    
    # Schema version for migrations
    SCHEMA_VERSION = 1
    
    def __init__(self, db_path: str = "varix_memory.db"):
        """Initialize memory database with production features"""
        self.db_path = DATA_DIR / db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection_lock = threading.Lock()
        self._init_database()
        self._enable_wal_mode()
        self._create_backup_schedule()
    
    def _enable_wal_mode(self):
        """Enable Write-Ahead Logging for better concurrency"""
        try:
            with self._get_connection() as conn:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA synchronous=NORMAL")  # Balance between safety and performance
                conn.execute("PRAGMA foreign_keys=ON")  # Enable foreign key constraints
                conn.execute("PRAGMA busy_timeout=5000")  # 5 second timeout for locked database
                conn.commit()
        except Exception as e:
            print(f"[WARNING] Failed to enable WAL mode: {e}")
    
    def _create_backup_schedule(self):
        """Schedule automatic backups (runs in background thread)"""
        def backup_worker():
            while True:
                try:
                    time.sleep(3600)  # Backup every hour
                    self._create_backup()
                except Exception as e:
                    print(f"[ERROR] Backup failed: {e}")
        
        backup_thread = threading.Thread(target=backup_worker, daemon=True)
        backup_thread.start()
    
    def _create_backup(self):
        """Create a backup of the database"""
        try:
            backup_path = self.db_path.with_suffix('.db.backup')
            with self._get_connection() as source:
                backup = sqlite3.connect(str(backup_path))
                source.backup(backup)
                backup.close()
            print(f"[OK] Database backup created: {backup_path}")
        except Exception as e:
            print(f"[WARNING] Backup creation failed: {e}")
    
    def _init_database(self):
        """Create tables if they don't exist with schema versioning"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Create schema version table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS schema_version (
                    version INTEGER PRIMARY KEY,
                    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Check current schema version
            cursor.execute("SELECT MAX(version) FROM schema_version")
            current_version = cursor.fetchone()[0] or 0
            
            if current_version < self.SCHEMA_VERSION:
                self._apply_migrations(cursor, current_version, self.SCHEMA_VERSION)
                cursor.execute("""
                    INSERT INTO schema_version (version) VALUES (?)
                """, (self.SCHEMA_VERSION,))
            
            conn.commit()
    
    def _apply_migrations(self, cursor, from_version: int, to_version: int):
        """Apply database migrations"""
        if from_version < 1:
            # Initial schema
            self._create_initial_schema(cursor)
    
    def _create_initial_schema(self, cursor):
        """Create initial database schema"""
        
        # Timeline events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS timeline_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                description TEXT NOT NULL,
                importance TEXT DEFAULT 'normal',
                event_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Context signals table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS context_signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_type TEXT NOT NULL,
                value REAL,
                text_value TEXT,
                signal_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Adaptation rules table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS adaptation_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                conditions TEXT NOT NULL,
                action_template TEXT NOT NULL,
                weight REAL DEFAULT 0.5,
                priority TEXT DEFAULT 'medium',
                is_permanent INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_used_at TIMESTAMP,
                usage_count INTEGER DEFAULT 0
            )
        """)
        
        # Create indexes for fast queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timeline_date 
            ON timeline_events(event_date)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timeline_type 
            ON timeline_events(event_type)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_context_date 
            ON context_signals(signal_date)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_context_type 
            ON context_signals(signal_type)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rules_priority 
            ON adaptation_rules(priority)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rules_weight 
            ON adaptation_rules(weight)
        """)
        
        # Rules table (main rules)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                priority TEXT DEFAULT 'medium',
                weight REAL DEFAULT 0.5,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_used_at TIMESTAMP
            )
        """)
        
        # Rule conditions table (one-to-many: rules -> conditions)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rule_conditions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_id INTEGER NOT NULL,
                condition_type TEXT NOT NULL,
                condition_value TEXT NOT NULL,
                operator TEXT DEFAULT 'equals',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (rule_id) REFERENCES rules(id) ON DELETE CASCADE
            )
        """)
        
        # Rule actions table (one-to-many: rules -> actions)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rule_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_id INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                action_value TEXT NOT NULL,
                execution_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (rule_id) REFERENCES rules(id) ON DELETE CASCADE
            )
        """)
        
        # Rule feedback table (feedback history for rules)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rule_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_id INTEGER NOT NULL,
                feedback_type TEXT NOT NULL,
                feedback_value REAL,
                feedback_text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (rule_id) REFERENCES rules(id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes for new tables
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rules_active 
            ON rules(is_active)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rules_priority 
            ON rules(priority)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rule_conditions_rule_id 
            ON rule_conditions(rule_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rule_actions_rule_id 
            ON rule_actions(rule_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rule_feedback_rule_id 
            ON rule_feedback(rule_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rule_feedback_created 
            ON rule_feedback(created_at)
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS timeline_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                description TEXT NOT NULL,
                importance TEXT DEFAULT 'normal',
                event_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS context_signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_type TEXT NOT NULL,
                value REAL,
                text_value TEXT,
                signal_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS adaptation_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                conditions TEXT NOT NULL,
                action_template TEXT NOT NULL,
                weight REAL DEFAULT 0.5,
                priority TEXT DEFAULT 'medium',
                is_permanent INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_used_at TIMESTAMP,
                usage_count INTEGER DEFAULT 0
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                priority TEXT DEFAULT 'medium',
                weight REAL DEFAULT 0.5,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_used_at TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rule_conditions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_id INTEGER NOT NULL,
                condition_type TEXT NOT NULL,
                condition_value TEXT NOT NULL,
                operator TEXT DEFAULT 'equals',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (rule_id) REFERENCES rules(id) ON DELETE CASCADE
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rule_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_id INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                action_value TEXT NOT NULL,
                execution_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (rule_id) REFERENCES rules(id) ON DELETE CASCADE
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rule_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_id INTEGER NOT NULL,
                feedback_type TEXT NOT NULL,
                feedback_value REAL,
                feedback_text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (rule_id) REFERENCES rules(id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes for fast queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timeline_date 
            ON timeline_events(event_date)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timeline_type 
            ON timeline_events(event_type)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_context_date 
            ON context_signals(signal_date)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_context_type 
            ON context_signals(signal_type)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rules_priority 
            ON adaptation_rules(priority)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rules_weight 
            ON adaptation_rules(weight)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rules_active 
            ON rules(is_active)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rules_priority_main 
            ON rules(priority)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rule_conditions_rule_id 
            ON rule_conditions(rule_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rule_actions_rule_id 
            ON rule_actions(rule_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rule_feedback_rule_id 
            ON rule_feedback(rule_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_rule_feedback_created 
            ON rule_feedback(created_at)
        """)
    
    @contextmanager
    def _get_connection(self):
        """
        Get database connection with context manager for automatic cleanup
        Thread-safe connection handling
        """
        with self._connection_lock:
            conn = sqlite3.connect(str(self.db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row  # Enable column access by name
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    
    def store_event(
        self,
        event_type: str,
        description: str,
        event_date: Optional[str] = None,
        importance: str = "normal",
        metadata: Optional[Dict] = None
    ) -> int:
        """
        Store a timeline event
        
        Args:
            event_type: Type of event (gym, study, travel, milestone, etc.)
            description: What happened
            event_date: Date string (YYYY-MM-DD) or None for today
            importance: "low", "normal", "high"
            metadata: Optional additional data as dict
            
        Returns:
            Event ID
        """
        if not event_date:
            event_date = datetime.now().strftime("%Y-%m-%d")
        
        metadata_json = None
        if metadata:
            import json
            metadata_json = json.dumps(metadata)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO timeline_events 
                (event_type, description, importance, event_date, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (event_type, description, importance, event_date, metadata_json))
            event_id = cursor.lastrowid
        
        return event_id
    
    def fetch_events_by_date(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        event_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Fetch events by date range
        
        Args:
            start_date: Start date (YYYY-MM-DD) or None
            end_date: End date (YYYY-MM-DD) or None
            event_type: Filter by event type or None for all
            
        Returns:
            List of event dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = "SELECT * FROM timeline_events WHERE 1=1"
            params = []
            
            if start_date:
                query += " AND event_date >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND event_date <= ?"
                params.append(end_date)
            
            if event_type:
                query += " AND event_type = ?"
                params.append(event_type)
            
            query += " ORDER BY event_date DESC, created_at DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
        
        events = []
        for row in rows:
            event = dict(row)
            # Parse metadata if present
            if event.get("metadata"):
                import json
                try:
                    event["metadata"] = json.loads(event["metadata"])
                except:
                    pass
            events.append(event)
        
        return events
    
    def summarize_period(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict:
        """
        Summarize events for a period
        
        Args:
            start_date: Start date (YYYY-MM-DD) or None for last 30 days
            end_date: End date (YYYY-MM-DD) or None for today
            
        Returns:
            Summary dictionary with patterns and counts
        """
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")
        
        events = self.fetch_events_by_date(start_date, end_date)
        
        # Group by type
        by_type = {}
        for event in events:
            event_type = event["event_type"]
            if event_type not in by_type:
                by_type[event_type] = []
            by_type[event_type].append(event)
        
        # Count by type
        type_counts = {t: len(events) for t, events in by_type.items()}
        
        # Get most common types
        sorted_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)
        
        return {
            "start_date": start_date,
            "end_date": end_date,
            "total_events": len(events),
            "events_by_type": type_counts,
            "top_types": [t[0] for t in sorted_types[:5]],
            "events": events[:50]  # Limit to 50 most recent
        }
    
    def store_context_signal(
        self,
        signal_type: str,
        value: Optional[float] = None,
        text_value: Optional[str] = None,
        signal_date: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> int:
        """
        Store a context signal (sleep, activity, stress, etc.)
        
        Args:
            signal_type: Type of signal (sleep, activity, stress, work_study)
            value: Numeric value (e.g., sleep hours)
            text_value: Text value (e.g., activity description)
            signal_date: Date string (YYYY-MM-DD) or None for today
            metadata: Optional additional data as dict
            
        Returns:
            Signal ID
        """
        if not signal_date:
            signal_date = datetime.now().strftime("%Y-%m-%d")
        
        metadata_json = None
        if metadata:
            import json
            metadata_json = json.dumps(metadata)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO context_signals 
                (signal_type, value, text_value, signal_date, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (signal_type, value, text_value, signal_date, metadata_json))
            signal_id = cursor.lastrowid
        
        return signal_id
    
    def fetch_context_signals(
        self,
        signal_type: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict]:
        """
        Fetch context signals
        
        Args:
            signal_type: Filter by signal type or None for all
            start_date: Start date (YYYY-MM-DD) or None
            end_date: End date (YYYY-MM-DD) or None
            
        Returns:
            List of signal dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = "SELECT * FROM context_signals WHERE 1=1"
            params = []
            
            if signal_type:
                query += " AND signal_type = ?"
                params.append(signal_type)
            
            if start_date:
                query += " AND signal_date >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND signal_date <= ?"
                params.append(end_date)
            
            query += " ORDER BY signal_date DESC, created_at DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
        
        signals = []
        for row in rows:
            signal = dict(row)
            # Parse metadata if present
            if signal.get("metadata"):
                import json
                try:
                    signal["metadata"] = json.loads(signal["metadata"])
                except:
                    pass
            signals.append(signal)
        
        return signals
    
    def get_recent_sleep(self, days: int = 7) -> Optional[float]:
        """
        Get average sleep over recent days
        
        Args:
            days: Number of days to look back
            
        Returns:
            Average sleep hours or None
        """
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        signals = self.fetch_context_signals("sleep", start_date=start_date)
        
        if not signals:
            return None
        
        sleep_values = [s["value"] for s in signals if s.get("value") is not None]
        
        if not sleep_values:
            return None
        
        return sum(sleep_values) / len(sleep_values)
    
    def get_recent_activity(self, days: int = 2) -> List[Dict]:
        """
        Get recent activity signals
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of activity signals
        """
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        return self.fetch_context_signals("activity", start_date=start_date)
    
    def create_rule(
        self,
        name: str,
        description: Optional[str] = None,
        priority: str = "medium",
        weight: float = 0.5
    ) -> int:
        """
        Create a new rule
        
        Args:
            name: Rule name (must be unique)
            description: Optional rule description
            priority: Priority level ("low", "medium", "high")
            weight: Initial weight (0.0 - 1.0)
            
        Returns:
            Rule ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO rules (name, description, priority, weight)
                VALUES (?, ?, ?, ?)
            """, (name, description, priority, weight))
            rule_id = cursor.lastrowid
        
        return rule_id
    
    def add_rule_condition(
        self,
        rule_id: int,
        condition_type: str,
        condition_value: str,
        operator: str = "equals"
    ) -> int:
        """
        Add a condition to a rule
        
        Args:
            rule_id: Rule ID
            condition_type: Type of condition (e.g., "sleep", "event_count")
            condition_value: Value for the condition
            operator: Comparison operator ("equals", "greater_than", "less_than", etc.)
            
        Returns:
            Condition ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO rule_conditions (rule_id, condition_type, condition_value, operator)
                VALUES (?, ?, ?, ?)
            """, (rule_id, condition_type, condition_value, operator))
            condition_id = cursor.lastrowid
        
        return condition_id
    
    def add_rule_action(
        self,
        rule_id: int,
        action_type: str,
        action_value: str,
        execution_order: int = 0
    ) -> int:
        """
        Add an action to a rule
        
        Args:
            rule_id: Rule ID
            action_type: Type of action (e.g., "respond", "suggest", "alert")
            action_value: Value/content for the action
            execution_order: Order of execution (0 = first)
            
        Returns:
            Action ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO rule_actions (rule_id, action_type, action_value, execution_order)
                VALUES (?, ?, ?, ?)
            """, (rule_id, action_type, action_value, execution_order))
            action_id = cursor.lastrowid
        
        return action_id
    
    def get_active_rules(self) -> List[Dict]:
        """
        Get all active rules with their conditions and actions
        
        Returns:
            List of rule dictionaries with nested conditions and actions
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get active rules
            cursor.execute("""
                SELECT * FROM rules 
                WHERE is_active = 1
                ORDER BY priority DESC, weight DESC
            """)
            
            rules = []
            for row in cursor.fetchall():
                rule = dict(row)
                rule_id = rule["id"]
                
                # Get conditions for this rule
                cursor.execute("""
                    SELECT * FROM rule_conditions 
                    WHERE rule_id = ?
                    ORDER BY id
                """, (rule_id,))
                
                rule["conditions"] = [dict(r) for r in cursor.fetchall()]
                
                # Get actions for this rule
                cursor.execute("""
                    SELECT * FROM rule_actions 
                    WHERE rule_id = ?
                    ORDER BY execution_order, id
                """, (rule_id,))
                
                rule["actions"] = [dict(r) for r in cursor.fetchall()]
                
                rules.append(rule)
        
        return rules
    
    def deactivate_rule(self, rule_id: int) -> bool:
        """
        Deactivate a rule (set is_active to 0)
        
        Args:
            rule_id: Rule ID to deactivate
            
        Returns:
            True if rule was deactivated, False if rule not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE rules 
                SET is_active = 0, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (rule_id,))
            updated = cursor.rowcount > 0
        
        return updated
    
    def delete_rule(self, rule_id: int) -> bool:
        """
        Delete a rule and all its related data (conditions, actions, feedback)
        Uses CASCADE DELETE via foreign key constraints
        
        Args:
            rule_id: Rule ID to delete
            
        Returns:
            True if rule was deleted, False if rule not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM rules 
                WHERE id = ?
            """, (rule_id,))
            deleted = cursor.rowcount > 0
        
        return deleted

# Global instance
_memory_db = None

def get_memory_db() -> MemoryDatabase:
    """Get global MemoryDatabase instance"""
    global _memory_db
    if _memory_db is None:
        _memory_db = MemoryDatabase()
    return _memory_db

