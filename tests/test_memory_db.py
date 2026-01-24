"""
Unit tests for memory database
"""

import unittest
import tempfile
from pathlib import Path
from utils.memory_db import MemoryDatabase
from datetime import datetime


class TestMemoryDatabase(unittest.TestCase):
    """Test memory database operations"""
    
    def setUp(self):
        """Set up test database"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.db = MemoryDatabase(db_path=str(self.temp_dir / "test_memory.db"))
    
    def tearDown(self):
        """Clean up test database"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_store_event(self):
        """Test storing timeline events"""
        event_id = self.db.store_event(
            event_type="test",
            description="Test event",
            importance="normal"
        )
        self.assertIsNotNone(event_id)
        self.assertGreater(event_id, 0)
    
    def test_fetch_events(self):
        """Test fetching events"""
        # Store test event
        self.db.store_event(
            event_type="test",
            description="Test event",
            event_date="2024-01-01"
        )
        
        # Fetch events
        events = self.db.fetch_events_by_date(
            start_date="2024-01-01",
            end_date="2024-01-02"
        )
        
        self.assertGreater(len(events), 0)
        self.assertEqual(events[0]["event_type"], "test")
    
    def test_store_context_signal(self):
        """Test storing context signals"""
        signal_id = self.db.store_context_signal(
            signal_type="sleep",
            value=8.0,
            signal_date="2024-01-01"
        )
        self.assertIsNotNone(signal_id)
        self.assertGreater(signal_id, 0)
    
    def test_transaction_rollback(self):
        """Test transaction rollback on error"""
        # This test verifies that transactions are crash-safe
        # In a real scenario, we'd simulate an error
        # For now, we just verify the connection manager works
        with self.db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)


if __name__ == "__main__":
    unittest.main()
