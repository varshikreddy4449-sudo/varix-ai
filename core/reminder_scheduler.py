"""
core/reminder_scheduler.py
Background Scheduler for Automatic Reminder Triggers
Runs continuously, checks for due reminders every 30 seconds, and triggers them
"""

import time
import threading
from datetime import datetime
from typing import Callable, Optional

from core.reminder_manager import get_reminder_manager


class ReminderScheduler:
    """Background scheduler that checks and triggers reminders"""
    
    def __init__(self, 
                 speak_callback: Optional[Callable[[str], None]] = None,
                 show_popup_callback: Optional[Callable[[str, datetime], None]] = None):
        """
        Initialize scheduler
        
        Args:
            speak_callback: Function to call with reminder text (for TTS)
            show_popup_callback: Function to call with reminder text and time (for UI)
        """
        self.reminder_manager = get_reminder_manager()
        self.speak_callback = speak_callback
        self.show_popup_callback = show_popup_callback
        self.is_running = False
        self.stop_event = threading.Event()  # Event for clean shutdown
        self.scheduler_thread: Optional[threading.Thread] = None
        self.check_interval = 30  # Check every 30 seconds (reduced battery usage while maintaining reliability)
    
    def start(self):
        """Start the background scheduler thread"""
        if self.is_running:
            print("[WARN] Scheduler already running")
            return
        
        self.is_running = True
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()
        print("[OK] Reminder scheduler started")
    
    def stop(self):
        """Stop the scheduler gracefully"""
        if not self.is_running:
            return
        
        self.is_running = False
        self.stop_event.set()  # Signal thread to stop
        
        # Wait for thread to finish gracefully
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5.0)
            if self.scheduler_thread.is_alive():
                print("[WARN] Scheduler thread did not stop within timeout")
            else:
                print("[OK] Reminder scheduler stopped gracefully")
        else:
            print("[OK] Reminder scheduler stopped")
    
    def _scheduler_loop(self):
        """Main scheduler loop - runs in background thread with exact timing"""
        print(f"[INFO] Scheduler loop started (checking every {self.check_interval} seconds)")
        
        while self.is_running and not self.stop_event.is_set():
            try:
                # Calculate exact wake time to prevent drift
                next_check_time = time.time() + self.check_interval
                
                # Get reminders that are due (time <= now)
                due_reminders = self.reminder_manager.get_due_reminders()
                
                # Trigger each due reminder (individual errors won't stop the loop)
                for reminder in due_reminders:
                    try:
                        self._trigger_reminder(reminder)
                    except Exception as e:
                        # Log error but continue processing other reminders
                        print(f"[ERROR] Failed to trigger reminder {reminder.get('id', 'unknown')}: {e}")
                        import traceback
                        traceback.print_exc()
                
                # Sleep until exact next check time (compensates for processing time)
                # Use stop_event.wait() for interruptible sleep
                sleep_time = next_check_time - time.time()
                if sleep_time > 0:
                    # Sleep in small chunks to allow immediate stop on stop_event
                    chunk_size = min(1.0, sleep_time)  # Check every second max
                    elapsed = 0
                    while elapsed < sleep_time and not self.stop_event.is_set():
                        time.sleep(min(chunk_size, sleep_time - elapsed))
                        elapsed += chunk_size
                # If processing took longer than interval, continue immediately
                
            except Exception as e:
                # Log exception with full traceback to prevent silent failures
                print(f"[ERROR] Scheduler loop error: {e}")
                import traceback
                traceback.print_exc()
                # Continue running even if there's an error
                # Use exact timing even in error case
                next_check_time = time.time() + self.check_interval
                sleep_time = next_check_time - time.time()
                if sleep_time > 0:
                    # Sleep in small chunks to allow immediate stop on stop_event
                    chunk_size = min(1.0, sleep_time)
                    elapsed = 0
                    while elapsed < sleep_time and not self.stop_event.is_set():
                        time.sleep(min(chunk_size, sleep_time - elapsed))
                        elapsed += chunk_size
    
    def _trigger_reminder(self, reminder: dict):
        """
        Trigger a single reminder (speak, show popup, mark as done)
        
        Args:
            reminder: Dict with 'id', 'text', 'remind_time', 'status'
        """
        reminder_id = reminder.get('id')
        reminder_text = reminder.get('text', 'Unknown reminder')
        remind_time = reminder.get('remind_time')
        
        if not reminder_id:
            print(f"[ERROR] Invalid reminder data (missing ID): {reminder}")
            return
        
        print(f"[REMINDER] Triggering reminder {reminder_id}: {reminder_text}")
        
        # Speak the reminder (if callback provided)
        if self.speak_callback:
            try:
                self.speak_callback(reminder_text)
            except Exception as e:
                print(f"[ERROR] Error speaking reminder {reminder_id}: {e}")
        
        # Show popup (if callback provided)
        if self.show_popup_callback:
            try:
                self.show_popup_callback(reminder_text, remind_time)
            except Exception as e:
                print(f"[ERROR] Error showing popup for reminder {reminder_id}: {e}")
        
        # Mark reminder as done (so it won't trigger again)
        # Wrap in try/except to ensure this doesn't crash the scheduler
        try:
            self.reminder_manager.mark_done(reminder_id)
        except Exception as e:
            print(f"[ERROR] Failed to mark reminder {reminder_id} as done: {e}")
            # Don't re-raise - reminder will be retriggered on next check, which is acceptable
    
    def set_speak_callback(self, callback: Callable[[str], None]):
        """Set callback function for speaking reminders"""
        self.speak_callback = callback
    
    def set_popup_callback(self, callback: Callable[[str, datetime], None]):
        """Set callback function for showing reminder popups"""
        self.show_popup_callback = callback


# Global scheduler instance
_scheduler = None

def get_scheduler(speak_callback=None, popup_callback=None) -> ReminderScheduler:
    """Get or create global scheduler instance"""
    global _scheduler
    if _scheduler is None:
        _scheduler = ReminderScheduler(speak_callback, popup_callback)
    return _scheduler

