"""
VARIX Assistant Memory System
Stores: Events, Tasks, Appointments, Notes
Provides: Daily Briefing, Past Recall
"""

import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
from config import DATA_DIR

class AssistantMemory:
    """
    Manages persistent memory for VARIX assistant
    Stores user events, tasks, appointments, and notes
    """
    
    def __init__(self, data_file: str = "assistant_memory.json"):
        self.data_file = DATA_DIR / data_file
        self._file_lock = threading.Lock()  # File-level lock for concurrent access protection
        self.memory = self._load_memory()
        self._ensure_structure()
    
    def _load_memory(self) -> Dict:
        """Load memory from JSON file with file locking and corruption handling"""
        with self._file_lock:  # Acquire lock for reading
            try:
                if self.data_file.exists():
                    with open(self.data_file, 'r', encoding='utf-8') as f:
                        try:
                            return json.load(f)
                        except json.JSONDecodeError as e:
                            # File is corrupted - log error and return default structure
                            print(f"ERROR: JSON file corrupted: {e}")
                            print(f"ERROR: File location: {self.data_file}")
                            print("WARNING: Returning default empty memory structure")
                            # Optionally backup corrupted file
                            try:
                                backup_path = self.data_file.with_suffix('.json.corrupted')
                                import shutil
                                shutil.copy2(self.data_file, backup_path)
                                print(f"WARNING: Corrupted file backed up to: {backup_path}")
                            except Exception:
                                pass  # Backup failed, continue anyway
                            return self._get_default_structure()
            except Exception as e:
                print(f"ERROR: Memory load error: {e}")
        
        # Default structure if file doesn't exist or load fails
        return self._get_default_structure()
    
    def _get_default_structure(self) -> Dict:
        """Get default empty memory structure"""
        return {
            "events": [],
            "tasks": [],
            "appointments": [],
            "notes": [],
            "timeline": [],  # Life timeline entries
            "reminders": []
        }
    
    def _ensure_structure(self):
        """Ensure the memory structure contains expected keys."""
        expected_keys = ["events", "tasks", "appointments", "notes", "timeline", "reminders"]
        for key in expected_keys:
            if key not in self.memory:
                self.memory[key] = []
    
    def _save_memory(self):
        """Save memory to JSON file with file locking and atomic writes"""
        with self._file_lock:  # Acquire lock for writing
            try:
                self.data_file.parent.mkdir(parents=True, exist_ok=True)
                
                # Atomic write: Write to temporary file first, then rename
                # This prevents corruption if process crashes during write
                temp_file = self.data_file.with_suffix('.json.tmp')
                
                try:
                    # Write to temporary file
                    with open(temp_file, 'w', encoding='utf-8') as f:
                        json.dump(self.memory, f, indent=2, ensure_ascii=False)
                    
                    # Atomic rename (replaces old file if it exists)
                    temp_file.replace(self.data_file)
                except Exception as e:
                    # Clean up temp file if rename fails
                    try:
                        if temp_file.exists():
                            temp_file.unlink()
                    except Exception:
                        pass
                    raise e
                    
            except Exception as e:
                print(f"ERROR: Memory save error: {e}")
                print(f"ERROR: Failed to save memory to: {self.data_file}")
                # Don't raise - allow system to continue with in-memory data
    
    def add_event(self, description: str, date: Optional[str] = None):
        """
        Add a user event (e.g., "I went to the gym today")
        
        Args:
            description: Event description
            date: Date string (YYYY-MM-DD) or None for today
        """
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        event = {
            "id": len(self.memory["events"]) + 1,
            "description": description,
            "date": date,
            "timestamp": datetime.now().isoformat()
        }
        
        self.memory["events"].append(event)
        self._save_memory()
    
    def add_task(self, description: str, due_date: Optional[str] = None):
        """
        Add a task
        
        Args:
            description: Task description
            due_date: Due date string (YYYY-MM-DD) or None
        """
        task = {
            "id": len(self.memory["tasks"]) + 1,
            "description": description,
            "due_date": due_date,
            "completed": False,
            "timestamp": datetime.now().isoformat()
        }
        
        self.memory["tasks"].append(task)
        self._save_memory()
    
    def add_appointment(
        self,
        description: str,
        date: str,
        time: Optional[str] = None
    ):
        """
        Add an appointment (also used for plans/tasks)
        
        Args:
            description: Appointment/plan/task description
            date: Date string (YYYY-MM-DD) or relative (e.g., "tomorrow", "monday", "january 15")
            time: Time string (HH:MM) or None
        """
        import re
        # Parse date using enhanced parser if not already in YYYY-MM-DD format
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', date):
            from utils.date_parser import parse_natural_date
            parsed_date = parse_natural_date(date)
            if parsed_date:
                date = parsed_date
            else:
                # Fallback to old logic
                if date.lower() == "today":
                    date = datetime.now().strftime("%Y-%m-%d")
                elif date.lower() == "tomorrow":
                    date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
                elif date.lower() == "yesterday":
                    date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
                else:
                    date = datetime.now().strftime("%Y-%m-%d")  # Default to today
        
        appointment = {
            "id": len(self.memory["appointments"]) + 1,
            "description": description,
            "date": date,
            "time": time,
            "timestamp": datetime.now().isoformat()
        }
        
        self.memory["appointments"].append(appointment)
        self._save_memory()

    def add_reminder(self, description: str, date: str, time: Optional[str] = None):
        """
        Add a reminder entry

        Args:
            description: Reminder description
            date: Date string (YYYY-MM-DD) or relative (e.g., "tomorrow")
            time: Time string (HH:MM) or None
        """
        # Parse relative dates
        if date.lower() == "today":
            date = datetime.now().strftime("%Y-%m-%d")
        elif date.lower() == "tomorrow":
            date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        elif date.lower() == "yesterday":
            date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        reminder = {
            "id": len(self.memory["reminders"]) + 1,
            "description": description,
            "date": date,
            "time": time,
            "completed": False,
            "timestamp": datetime.now().isoformat()
        }

        self.memory["reminders"].append(reminder)
        self._save_memory()

    def get_upcoming_reminders(self, days: int = 7) -> List[Dict]:
        """
        Return reminders scheduled from today up to `days` ahead (inclusive).
        """
        today = datetime.now().date()
        end_date = today + timedelta(days=days)
        upcoming = []
        for r in self.memory.get("reminders", []):
            try:
                rdate = datetime.strptime(r["date"], "%Y-%m-%d").date()
            except Exception:
                continue
            if today <= rdate <= end_date and not r.get("completed", False):
                upcoming.append(r)
        return upcoming

    def get_due_reminders(self) -> List[Dict]:
        """
        Return reminders that are due (date <= today) and not completed.
        """
        today = datetime.now().date()
        due = []
        for r in self.memory.get("reminders", []):
            try:
                rdate = datetime.strptime(r["date"], "%Y-%m-%d").date()
            except Exception:
                continue
            if rdate <= today and not r.get("completed", False):
                due.append(r)
        return due

    def mark_reminder_completed(self, reminder_id: int) -> bool:
        """
        Mark a reminder completed by id. Returns True if found and marked.
        """
        for r in self.memory.get("reminders", []):
            if r.get("id") == reminder_id:
                r["completed"] = True
                self._save_memory()
                return True
        return False
    
    def add_note(self, content: str):
        """
        Add a note
        
        Args:
            content: Note content
        """
        note = {
            "id": len(self.memory["notes"]) + 1,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        
        self.memory["notes"].append(note)
        self._save_memory()
    
    def get_daily_briefing(self, target_date: Optional[str] = None) -> str:
        """
        Generate daily briefing for a specific date (or today if not specified)
        
        Args:
            target_date: Date string (YYYY-MM-DD) or None for today
        
        Returns:
            Formatted briefing text
        """
        if not target_date:
            today = datetime.now().strftime("%Y-%m-%d")
        else:
            today = target_date
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        briefing_parts = []
        
        # Today's appointments
        today_appointments = [
            apt for apt in self.memory["appointments"]
            if apt["date"] == today
        ]
        
        if today_appointments:
            apt_text = "Today you have "
            apt_list = []
            for apt in today_appointments:
                desc = apt["description"]
                if apt.get("time"):
                    desc = f"{desc} at {apt['time']}"
                apt_list.append(desc)
            
            if len(apt_list) == 1:
                apt_text += apt_list[0]
            else:
                apt_text += ", ".join(apt_list[:-1]) + f", and {apt_list[-1]}"
            
            briefing_parts.append(apt_text)
        
        # Today's tasks
        today_tasks = [
            task for task in self.memory["tasks"]
            if not task["completed"] and (
                task.get("due_date") == today or not task.get("due_date")
            )
        ]
        
        if today_tasks:
            task_text = f"You have {len(today_tasks)} pending task"
            if len(today_tasks) > 1:
                task_text += "s"
            briefing_parts.append(task_text)
        
        # Recent events (yesterday)
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        yesterday_events = [
            event for event in self.memory["events"]
            if event["date"] == yesterday
        ]
        
        if yesterday_events:
            event_text = "Yesterday you "
            event_list = [event["description"] for event in yesterday_events]
            if len(event_list) == 1:
                event_text += event_list[0]
            else:
                event_text += ", ".join(event_list[:-1]) + f", and {event_list[-1]}"
            briefing_parts.append(event_text)
        
        if not briefing_parts:
            return "You have a clear day ahead. No appointments or tasks scheduled."
        
        return ". ".join(briefing_parts) + "."
    
    def add_timeline_entry(self, event_type: str, description: str, importance: str = "normal", date: Optional[str] = None):
        """
        Add entry to life timeline (not raw chat history)
        
        Args:
            event_type: Category (gym, study, travel, milestone, etc.)
            description: What happened
            importance: "low", "normal", "high"
            date: Date string or None for today
        """
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        timeline_entry = {
            "id": len(self.memory["timeline"]) + 1,
            "type": event_type,
            "description": description,
            "importance": importance,
            "date": date,
            "timestamp": datetime.now().isoformat()
        }
        
        self.memory["timeline"].append(timeline_entry)
        self._save_memory()
    
    def get_timeline_summary(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> str:
        """
        Get summarized timeline patterns (not raw logs)
        
        Args:
            start_date: Start date (YYYY-MM-DD) or None for last month
            end_date: End date (YYYY-MM-DD) or None for today
            
        Returns:
            Natural language summary of life patterns
        """
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")
        
        relevant_entries = [
            e for e in self.memory["timeline"]
            if start_date <= e["date"] <= end_date
        ]
        
        if not relevant_entries:
            return f"I don't have records for that period."
        
        # Group by type and summarize patterns
        by_type = {}
        for entry in relevant_entries:
            event_type = entry["type"]
            if event_type not in by_type:
                by_type[event_type] = []
            by_type[event_type].append(entry)
        
        summary_parts = []
        
        # Gym/activity patterns
        if "gym" in by_type or "workout" in by_type or "fitness" in by_type:
            gym_entries = by_type.get("gym", []) + by_type.get("workout", []) + by_type.get("fitness", [])
            summary_parts.append(f"focused on gym consistency with {len(gym_entries)} sessions")
        
        # Study/work patterns
        if "study" in by_type or "work" in by_type:
            study_entries = by_type.get("study", []) + by_type.get("work", [])
            topics = list(set([e["description"] for e in study_entries]))[:3]
            if topics:
                summary_parts.append(f"worked on {', '.join(topics)}")
        
        # Travel
        if "travel" in by_type:
            travel_entries = by_type["travel"]
            destinations = [e["description"] for e in travel_entries]
            summary_parts.append(f"traveled to {', '.join(destinations)}")
        
        # Milestones
        if "milestone" in by_type:
            milestone_entries = by_type["milestone"]
            summary_parts.append(f"reached {len(milestone_entries)} milestones")
        
        if summary_parts:
            return "You were " + ", ".join(summary_parts) + "."
        
        return "You had various activities during that period."
    
    def get_past_recall(self, date_str: Optional[str] = None) -> str:
        """
        Recall past activities for a specific date
        
        Args:
            date_str: Date string (YYYY-MM-DD) or relative (e.g., "yesterday", "Monday")
            
        Returns:
            Formatted recall text
        """
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")
        
        # Parse relative dates
        date_str_lower = date_str.lower()
        if date_str_lower == "today":
            target_date = datetime.now().strftime("%Y-%m-%d")
        elif date_str_lower == "yesterday":
            target_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        elif date_str_lower in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]:
            # Find most recent occurrence of that weekday
            days_ahead = {
                "monday": 0, "tuesday": 1, "wednesday": 2,
                "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6
            }
            today_weekday = datetime.now().weekday()
            target_weekday = days_ahead[date_str_lower]
            days_diff = (today_weekday - target_weekday) % 7
            if days_diff == 0:
                days_diff = 7  # If today is that day, get last week's
            target_date = (datetime.now() - timedelta(days=days_diff)).strftime("%Y-%m-%d")
        else:
            target_date = date_str
        
        recall_parts = []
        
        # Events on that date
        date_events = [
            event for event in self.memory["events"]
            if event["date"] == target_date
        ]
        
        if date_events:
            event_text = "You "
            event_list = [event["description"] for event in date_events]
            if len(event_list) == 1:
                event_text += event_list[0]
            else:
                event_text += ", ".join(event_list[:-1]) + f", and {event_list[-1]}"
            recall_parts.append(event_text)
        
        # Appointments on that date
        date_appointments = [
            apt for apt in self.memory["appointments"]
            if apt["date"] == target_date
        ]
        
        if date_appointments:
            apt_text = "You had "
            apt_list = []
            for apt in date_appointments:
                desc = apt["description"]
                if apt.get("time"):
                    desc = f"{desc} at {apt['time']}"
                apt_list.append(desc)
            
            if len(apt_list) == 1:
                apt_text += apt_list[0]
            else:
                apt_text += ", ".join(apt_list[:-1]) + f", and {apt_list[-1]}"
            recall_parts.append(apt_text)
        
        if not recall_parts:
            return f"I don't have any records for {date_str}."
        
        return ". ".join(recall_parts) + "."
    
    def parse_appointment_from_text(self, text: str) -> Optional[Dict]:
        """
        Parse appointment/plan/task information from natural language
        
        Args:
            text: Natural language text (e.g., "I have a doctor appointment tomorrow at 10 AM", 
                  "I have a plan on Monday", "task on January 15")
            
        Returns:
            {"description": str, "date": str, "time": str} or None
        """
        from utils.date_parser import parse_natural_date
        
        text_lower = text.lower()
        
        # Extract time
        time = None
        import re
        time_pattern = r'(\d{1,2})\s*(am|pm|:?\d{2})'
        time_match = re.search(time_pattern, text_lower)
        if time_match:
            hour = time_match.group(1)
            period = time_match.group(2) if len(time_match.groups()) > 1 else ""
            if "am" in period or "pm" in period:
                time = f"{hour} {period.upper()}"
            else:
                time = f"{hour}:{period}"
        
        # Extract date using enhanced parser
        parsed_date = parse_natural_date(text)
        date = parsed_date if parsed_date else "today"
        
        # Extract description - smarter extraction by finding "to" after date
        description = text
        text_lower = text.lower()
        
        # Find position of date-related words to extract what comes after
        date_indicators = ['on monday', 'on tuesday', 'on wednesday', 'on thursday', 'on friday', 
                          'on saturday', 'on sunday', 'on january', 'on february', 'on march', 
                          'on april', 'on may', 'on june', 'on july', 'on august', 'on september',
                          'on october', 'on november', 'on december', 'tomorrow', 'today', 
                          'next week', 'next month']
        
        # Try to find "to" after date to extract description
        for indicator in date_indicators:
            if indicator in text_lower:
                idx = text_lower.find(indicator)
                # Look for "to" after the date
                after_date = text[idx + len(indicator):]
                to_idx = after_date.lower().find(' to ')
                if to_idx != -1:
                    description = after_date[to_idx + 4:].strip()
                    break
        
        # If "to" method didn't work, use regex cleaning
        if description == text:
            # Remove leading phrases
            description = re.sub(r'^\s*(i have|i had|appointment|meeting|plan|task|schedule)\s+(a\s+)?', '', description, flags=re.IGNORECASE)
            description = re.sub(r'\s+(on|at|for)\s+', ' ', description, flags=re.IGNORECASE)
            
            # Remove time patterns first
            description = re.sub(r'\b\d{1,2}\s*(am|pm|:?\d{2})\b', '', description, flags=re.IGNORECASE)
            
            # Remove date words
            date_words = ['tomorrow', 'today', 'yesterday', 'monday', 'tuesday', 'wednesday', 'thursday', 
                         'friday', 'saturday', 'sunday', 'january', 'february', 'march', 'april', 'may',
                         'june', 'july', 'august', 'september', 'october', 'november', 'december',
                         'jan', 'feb', 'mar', 'apr', 'jun', 'jul', 'aug', 'sep', 'sept', 'oct', 'nov', 'dec',
                         'next', 'week', 'month']
            
            for word in date_words:
                description = re.sub(rf'\b{word}\b', '', description, flags=re.IGNORECASE)
            
            # Remove date patterns (month + day)
            description = re.sub(r'\b\d{1,2}\s+(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)\b', '', description, flags=re.IGNORECASE)
            description = re.sub(r'\b(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2}\b', '', description, flags=re.IGNORECASE)
            description = re.sub(r'\b\d{1,2}(st|nd|rd|th)\b', '', description, flags=re.IGNORECASE)
        
        # Clean up connecting words
        description = re.sub(r'^\s*(to|the|a|an)\s+', '', description, flags=re.IGNORECASE)
        description = re.sub(r'\s+', ' ', description).strip()
        
        if description:
            return {
                "description": description,
                "date": date,
                "time": time
            }
        
        return None

# Global instance
_memory = None

def get_memory() -> AssistantMemory:
    """Get global AssistantMemory instance"""
    global _memory
    if _memory is None:
        _memory = AssistantMemory()
    return _memory

