"""
VARIX General Mode Handler
Handles: time, date, weather, open apps, Google Maps, Assistant Memory
Supports mixed intents naturally
"""

import datetime
import webbrowser
import re
from typing import Optional
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.maps_helper import get_maps_helper
from utils.assistant_memory import get_memory
from utils.context_engine import get_context_engine
from utils.intelligence_core import (
    get_intent_ahead, get_decision_simulator, get_trust_memory
)
from utils.rule_response import integrate_rule_suggestion
from utils.rule_feedback import capture_rule_feedback, detect_feedback_from_input
from utils.ollama_phrasing import phrase_response
from utils.rule_trust import (
    handle_forget_rule_command, handle_consent_response, 
    handle_remember_command, ask_for_consent, is_consent_required
)
from utils.adaptation_engine import get_adaptation_engine
from api_services import get_weather

class GeneralMode:
    """
    General Purpose Assistant Mode
    Handles all general queries and mixed intents seamlessly
    """
    
    def __init__(self):
        self.maps_helper = get_maps_helper()
        self.memory = get_memory()
        self.context_engine = get_context_engine()
        self.intent_ahead = get_intent_ahead()
        self.decision_sim = get_decision_simulator()
        self.trust_memory = get_trust_memory()
        self.last_searched_place = None
        self.last_action = None
        self.last_suggestion_rule_id = None  # Track last suggested rule for feedback
        self.adaptation_engine = get_adaptation_engine()  # Adaptation engine for behavior patterns
    
    def process(self, user_input: str) -> str:
        """
        Process general mode request with mixed intent support
        
        Args:
            user_input: User query (may contain multiple intents)
            
        Returns:
            Response text (always returns a string, never None)
        """
        text_lower = user_input.lower() if user_input else ""
        
        # Handle rule feedback (accept/reject/ignore)
        if self.last_suggestion_rule_id:
            feedback_type = detect_feedback_from_input(user_input)
            if feedback_type:
                # Explicit feedback: accept or reject
                capture_rule_feedback(self.last_suggestion_rule_id, feedback_type)
            else:
                # No explicit feedback detected: mark as ignored
                capture_rule_feedback(self.last_suggestion_rule_id, "ignored")
            # Clear suggestion tracking after processing feedback
            self.last_suggestion_rule_id = None
        
        # Trust-Based Memory: Handle forget commands first
        forget_response = self.trust_memory.handle_forget_command(user_input)
        if forget_response:
            return forget_response
        
        # Trust-Based Rule Persistence: Handle "remember this" command
        remember_response = handle_remember_command(user_input)
        if remember_response:
            return remember_response
        
        # Trust-Based Rule Persistence: Handle forget commands (removes rule + feedback)
        forget_rule_response = handle_forget_rule_command(user_input)
        if forget_rule_response:
            return forget_rule_response
        
        # Trust-Based Rule Persistence: Handle consent responses (yes/no to remember pattern)
        consent_response = handle_consent_response(user_input)
        if consent_response:
            return consent_response
        
        # Decision Simulator: Check for decision queries
        decision_response = self.decision_sim.simulate_decision(user_input)
        if decision_response:
            return decision_response
        
        # Personal Context: Detect stress and record (always check, even with mixed intents)
        self.context_engine.detect_stress(user_input)
        
        # Energy & Time-Aware: Get time context for tone adaptation
        time_context = self.context_engine.get_time_context()
        
        # MIXED INTENT HANDLING: Support multiple intents in one sentence
        # Example: "I feel low... remind me to call the doctor tomorrow"
        responses = []
        
        # Check for emotional/contextual content (but don't return early if there are actions)
        contextual_insight = None
        if any(word in text_lower for word in ["feel", "feeling", "low", "sad", "stressed", "tired", "anxious"]):
            contextual_insight = self.context_engine.get_contextual_insight(user_input)
        
        # Check for reminder requests (can coexist with emotional content)
        if any(phrase in text_lower for phrase in [
            "remind me", "set a reminder", "reminder to", "remind me to"
        ]):
            reminder_response = self._handle_create_reminder(user_input)
            if reminder_response:
                responses.append(reminder_response)
        
        # If we have a reminder response, return it (with optional context)
        if responses:
            response_text = responses[0]
            if contextual_insight:
                # Combine: acknowledge emotion, then handle reminder
                response_text = f"{contextual_insight} {response_text}"
            
            # Subtly add rule suggestion if available (optional, doesn't override intent)
            if self.last_suggestion_rule_id is None:
                response_text, rule_id = integrate_rule_suggestion(response_text, weight_threshold=0.4)
                if rule_id:
                    self.last_suggestion_rule_id = rule_id
            
            # Ollama phrasing: natural language (HOW to say it)
            response_text = phrase_response(response_text, user_input, "general")
            # Ensure we always return a string (never None)
            return response_text if response_text is not None else "I've processed your reminder request."
        
        # Assistant Memory - Plans/Tasks/Appointments (check BEFORE maps to avoid conflicts)
        if any(phrase in text_lower for phrase in [
            "appointment", "meeting", "schedule", "i have a plan", "plan on", "task on", "i have plans"
        ]):
            response = self._handle_appointment(user_input)
            # Ollama phrasing: natural language (HOW to say it)
            response = phrase_response(response, user_input, "general")
            # Ensure we always return a string (never None)
            return response if response is not None else "I've recorded your appointment."
        
        # Google Maps queries
        if any(word in text_lower for word in [
            "find", "nearest", "hospital", "restaurant", "atm", "petrol", "gas",
            "bunk", "pharmacy", "store", "shop", "near me", "around me"
        ]):
            return self._handle_maps_search(user_input)
        
        # Distance queries
        if any(phrase in text_lower for phrase in [
            "how far", "distance", "how long", "how much time"
        ]):
            return self._handle_distance_query()
        
        # Directions queries
        if any(phrase in text_lower for phrase in [
            "open directions", "navigate", "directions", "driving mode", "show route"
        ]):
            return self._handle_directions()
        
        # Call place queries
        if any(phrase in text_lower for phrase in [
            "call", "phone number", "contact"
        ]):
            return self._handle_call_place()
        
        # Assistant Memory - Events
        if any(phrase in text_lower for phrase in [
            "i went", "i did", "i studied", "i logged", "i completed"
        ]):
            response = self._handle_event(user_input)
            # Add to timeline
            self._extract_and_record_timeline(user_input)
            # Ollama phrasing: natural language (HOW to say it)
            response = phrase_response(response, user_input, "general")
            # Ensure we always return a string (never None)
            return response if response is not None else "I've recorded that event."
        
        # Timeline queries (month/year patterns)
        if any(phrase in text_lower for phrase in [
            "what was i doing", "last month", "last week", "what happened"
        ]):
            return self._handle_timeline_query(user_input)
        
        # Assistant Memory - Daily Briefing (supports date queries like "briefing for monday")
        # MUST CHECK BEFORE date queries to avoid conflicts
        if any(phrase in text_lower for phrase in [
            "daily briefing", "brief me", "what do i have", "what's my day", "what's today",
            "what do i have on", "briefing for", "what tasks", "tasks today", "reminders today"
        ]):
            response = self._handle_daily_briefing(user_input)
            # Ollama phrasing: natural language (HOW to say it)
            response = phrase_response(response, user_input, "general")
            # Ensure we always return a string (never None)
            return response if response is not None else "Here's your daily briefing."
        
        # Assistant Memory - Past Recall
        if any(phrase in text_lower for phrase in [
            "what did i do", "tell me about", "recall", "remember"
        ]):
            response = self._handle_past_recall(user_input)
            # Ollama phrasing: natural language (HOW to say it)
            response = phrase_response(response, user_input, "general")
            # Ensure we always return a string (never None)
            return response if response is not None else "I've retrieved that information for you."
        
        # Time queries (but not if it's part of "what time" in briefing query)
        if any(word in text_lower for word in ["time", "what time", "tell time", "current time"]) and \
           "what do i have" not in text_lower and "tasks" not in text_lower:
            return self._handle_time()
        
        # Date queries (but not if it's part of briefing query)
        if any(word in text_lower for word in ["date", "what date"]) and \
           "what do i have" not in text_lower and "tasks" not in text_lower and "briefing" not in text_lower:
            return self._handle_date()
        
        # Weather queries
        if "weather" in text_lower:
            return self._handle_weather()
        
        # App launching
        if "open" in text_lower:
            return self._handle_app_launch(user_input)
        
        # General questions
        if any(word in text_lower for word in ["what", "who", "where", "when", "how"]):
            return self._handle_question(user_input)
        
        # Personal Context: Check for contextual insight (e.g., "I feel tired")
        if contextual_insight:
            # Subtly add rule suggestion if available
            if self.last_suggestion_rule_id is None:
                contextual_insight, rule_id = integrate_rule_suggestion(contextual_insight, weight_threshold=0.3)
                if rule_id:
                    self.last_suggestion_rule_id = rule_id
            # Ensure we always return a string (never None)
            return contextual_insight if contextual_insight is not None else "I understand how you're feeling."
        
        # Default response with time awareness
        default_response = None
        if time_context["period"] == "night":
            default_response = "It's getting late. How can I help?"
        elif time_context["period"] == "morning":
            default_response = "Good morning. What can I help you with?"
        else:
            default_response = "I'm ready to help. You can ask me about time, weather, places, or your schedule."
        
        # Subtly add rule suggestion to default response if available
        if self.last_suggestion_rule_id is None:
            default_response, rule_id = integrate_rule_suggestion(default_response, weight_threshold=0.3)
            if rule_id:
                self.last_suggestion_rule_id = rule_id
        
        # Ollama phrasing: natural language (HOW to say it)
        default_response = phrase_response(default_response, user_input, "general")
        # Ensure we always return a string (never None)
        return default_response if default_response is not None else "I'm ready to help. What would you like to know?"
    
    def _handle_create_reminder(self, user_input: str) -> Optional[str]:
        """
        Handle reminder creation from natural language using SQLite reminder system
        
        Args:
            user_input: Natural language reminder request
            
        Returns:
            Confirmation message or None
        """
        # Use the new intent detector and reminder system
        from core.intent_detector import IntentDetector
        from core.reminder_manager import get_reminder_manager
        from core.time_parser import TimeParser
        
        intent_detector = IntentDetector()
        reminder_manager = get_reminder_manager()
        time_parser = TimeParser()
        
        # Detect intent
        result = intent_detector.detect(user_input)
        
        if result["intent"].value != "add_reminder":
            return None  # Not a reminder request
        
        # Extract reminder data
        reminder_data = result.get("data", {})
        reminder_text = reminder_data.get("text", "")
        remind_time = reminder_data.get("datetime")  # Intent detector returns 'datetime' key
        
        if not reminder_text or not remind_time:
            # Try to parse manually if intent detector didn't extract properly
            reminder_text = intent_detector._extract_reminder_text(user_input)
            remind_time = time_parser.parse_natural_time(user_input)
            
            if not reminder_text or not remind_time:
                return "I couldn't understand the reminder details. Please try again, like 'remind me to drink water in 1 minute' or 'remind me to call mom tomorrow at 3 PM'."
        
        # Add reminder to SQLite database
        try:
            reminder_id = reminder_manager.add_reminder(reminder_text, remind_time)
            print(f"[OK] Reminder added: ID={reminder_id}, Text='{reminder_text}', Time={remind_time}")
        except Exception as e:
            print(f"[ERROR] Failed to add reminder: {e}")
            return f"Sorry, I couldn't save that reminder. Error: {e}"
        
        # Format confirmation
        from datetime import datetime
        now = datetime.now()
        time_diff = remind_time - now
        
        if time_diff.total_seconds() < 60:
            response = f"Got it. I'll remind you to {reminder_text} in {int(time_diff.total_seconds())} seconds."
        elif time_diff.total_seconds() < 3600:
            response = f"Got it. I'll remind you to {reminder_text} in {int(time_diff.total_seconds() / 60)} minutes."
        else:
            time_str = remind_time.strftime("%I:%M %p")
            date_str = remind_time.strftime("%B %d")
            if remind_time.date() == now.date():
                response = f"Got it. I'll remind you to {reminder_text} today at {time_str}."
            elif remind_time.date() == (now.date() + timedelta(days=1)):
                response = f"Got it. I'll remind you to {reminder_text} tomorrow at {time_str}."
            else:
                response = f"Got it. I'll remind you to {reminder_text} on {date_str} at {time_str}."
        
        # Adaptation: Check for timing preferences and suggest adaptation if pattern detected
        try:
            # Determine reminder type for adaptation tracking
            reminder_type = "general"
            reminder_text_lower = reminder_text.lower()
            if any(word in reminder_text_lower for word in ["workout", "exercise", "gym", "run"]):
                reminder_type = "workout"
            elif any(word in reminder_text_lower for word in ["medication", "medicine", "pill"]):
                reminder_type = "medication"
            
            # Build context for adaptation
            context = {
                "time_of_day": remind_time.strftime("%H:%M"),
                "day_of_week": remind_time.strftime("%A"),
                "reminder_type": reminder_type
            }
            
            # Check for adaptation suggestion (only suggests, never auto-changes)
            event_type = f"{reminder_type}_reminder"
            adaptation_suggestion = self.adaptation_engine.suggest_adaptation(event_type, context)
            if adaptation_suggestion:
                response += f" {adaptation_suggestion}"
        except Exception as e:
            # Fail silently - adaptation is optional
            pass
        
        # Track action for proactive suggestion
        self.last_action = "reminder_created"
        self.intent_ahead.track_action("reminder_created")
        
        # Append suggestion if appropriate
        suggestion = self._get_proactive_suggestion()
        if suggestion:
            response += f" {suggestion}"
        
        return response
    
    def _parse_reminder_from_text(self, text: str) -> Optional[dict]:
        """Parse reminder information from natural language"""
        text_lower = text.lower()
        
        # Extract the reminder part (after "remind me" or similar)
        reminder_start = None
        for phrase in ["remind me to", "remind me", "set a reminder", "reminder to"]:
            idx = text_lower.find(phrase)
            if idx != -1:
                reminder_start = idx + len(phrase)
                break
        
        if reminder_start is None:
            return None
        
        # Extract reminder text
        reminder_text = text[reminder_start:].strip()
        reminder_text_lower = reminder_text.lower()
        
        # Extract time
        time = None
        time_pattern = r'(\d{1,2})\s*(am|pm|:?\d{2})'
        time_match = re.search(time_pattern, reminder_text_lower)
        if time_match:
            hour = time_match.group(1)
            period = time_match.group(2) if len(time_match.groups()) > 1 else ""
            if "am" in period or "pm" in period:
                time = f"{hour} {period.upper()}"
        
        # Extract date
        date = None
        if "tomorrow" in reminder_text_lower:
            date = "tomorrow"
        elif "today" in reminder_text_lower:
            date = "today"
        
        # Clean description
        description = reminder_text
        description = re.sub(r'\b(tomorrow|today|yesterday)\b', '', description, flags=re.IGNORECASE)
        description = re.sub(r'\b\d{1,2}\s*(am|pm|:?\d{2})\b', '', description, flags=re.IGNORECASE)
        description = description.strip()
        
        if description:
            return {"description": description, "date": date or "today", "time": time}
        return None
    
    def _get_proactive_suggestion(self) -> Optional[str]:
        """Get proactive suggestion based on last action"""
        if not self.last_action:
            return None
        if not self.intent_ahead.should_suggest(self.last_action):
            return None
        return self.intent_ahead.get_suggestion(self.last_action)
    
    def _handle_maps_search(self, user_input: str) -> str:
        """Handle Google Maps place search"""
        text_lower = user_input.lower()
        rank_by = "prominence" if "best rated" in text_lower or "top rated" in text_lower else "distance"
        
        place_types = {
            "hospital": ["hospital", "clinic", "medical"],
            "restaurant": ["restaurant", "cafe", "dining", "food"],
            "atm": ["atm", "bank"],
            "petrol": ["petrol", "gas", "fuel", "bunk"],
            "pharmacy": ["pharmacy", "drugstore"],
            "store": ["store", "shop", "mall"]
        }
        
        place_type = None
        for key, keywords in place_types.items():
            if any(kw in text_lower for kw in keywords):
                place_type = key
                break
        
        if not place_type:
            place_type = "place"
        
        user_location = self.maps_helper.get_user_location()
        places = self.maps_helper.search_places(place_type, user_location, rank_by)
        
        if not places:
            return "I couldn't find any places matching your search. Please check your Google Maps API key."
        
        self.last_searched_place = places[0]
        self.maps_helper.last_searched_place = places[0]
        
        place = places[0]
        response = self.maps_helper.format_place_response(place)
        
        if len(places) > 1:
            response += f" I found {len(places)} places nearby."
        
        self.last_action = "place_found"
        self.intent_ahead.track_action("place_found")
        
        suggestion = self._get_proactive_suggestion()
        if suggestion:
            response += f" {suggestion}"
        
        return response
    
    def _handle_distance_query(self) -> str:
        """Handle distance and ETA queries"""
        place = self.maps_helper.last_searched_place or self.last_searched_place
        if not place:
            return "I don't have a location in context. Please search for a place first, like 'find nearest hospital'."
        
        user_location = self.maps_helper.get_user_location()
        if not user_location:
            return "I need your location to calculate distance. Please set your location or enable geolocation."
        
        place_location = place.get("geometry", {}).get("location", {})
        if not place_location:
            return "I couldn't determine the location of that place."
        
        distance_info = self.maps_helper.get_distance_and_eta(
            user_location, place_location, "driving"
        )
        
        if not distance_info:
            return "I couldn't calculate the distance. Please check your Google Maps API key."
        
        distance = distance_info.get("distance", "")
        duration = distance_info.get("duration", "")
        return f"It's about {distance} away, and should take around {duration} by car."
    
    def _handle_directions(self) -> str:
        """Handle directions request"""
        place = self.maps_helper.last_searched_place or self.last_searched_place
        if not place:
            return "I don't have a destination in context. Please search for a place first."
        
        user_location = self.maps_helper.get_user_location()
        if not user_location:
            return "I need your location to open directions. Please set your location or enable geolocation."
        
        place_location = place.get("geometry", {}).get("location", {})
        if not place_location:
            return "I couldn't determine the location of that place."
        
        try:
            self.maps_helper.open_directions(user_location, place_location, "driving")
            place_name = place.get("name", "the destination")
            response = f"Opening directions to {place_name} in your browser."
            
            self.last_action = "directions_opened"
            self.intent_ahead.track_action("directions_opened")
            
            suggestion = self._get_proactive_suggestion()
            if suggestion:
                response += f" {suggestion}"
            
            return response
        except Exception as e:
            return f"Could not open directions: {str(e)}"
    
    def _handle_call_place(self) -> str:
        """Handle call place request"""
        place = self.maps_helper.last_searched_place or self.last_searched_place
        if not place:
            return "I don't have a place in context. Please search for a place first."
        
        phone = self.maps_helper.get_place_phone(place)
        if not phone:
            return f"I couldn't find a phone number for {place.get('name', 'that place')}."
        
        place_name = place.get("name", "the place")
        try:
            webbrowser.open(f"tel:{phone.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')}")
            return f"Calling {place_name} at {phone}."
        except Exception:
            return f"The phone number for {place_name} is {phone}. You can call them directly."
    
    def _handle_appointment(self, user_input: str) -> str:
        """Handle appointment storage"""
        appointment = self.memory.parse_appointment_from_text(user_input)
        
        if not appointment:
            return "I couldn't understand the appointment details. Please try again, like 'I have a doctor appointment tomorrow at 10 AM'."
        
        self.memory.add_appointment(
            appointment["description"],
            appointment["date"],
            appointment.get("time")
        )
        
        date_str = appointment["date"]
        time_str = appointment.get("time", "")
        
        response = f"Got it. I've saved your {appointment['description']}"
        if date_str:
            response += f" for {date_str}"
        if time_str:
            response += f" at {time_str}"
        response += "."
        
        self.last_action = "appointment_saved"
        self.intent_ahead.track_action("appointment_saved")
        
        suggestion = self._get_proactive_suggestion()
        if suggestion:
            response += f" {suggestion}"
        
        return response
    
    def _handle_event(self, user_input: str) -> str:
        """Handle event storage"""
        date = None
        text_lower = user_input.lower()
        
        if "today" in text_lower:
            date = "today"
        elif "yesterday" in text_lower:
            date = "yesterday"
        elif "tomorrow" in text_lower:
            date = "tomorrow"
        
        description = user_input
        # Remove "I went", "I did", etc. but keep the action
        # Match patterns like "I went to", "I did", "I studied"
        description = re.sub(r'^\s*i\s+(went\s+to\s+|did\s+|studied\s+|logged\s+|completed\s+)', '', description, flags=re.IGNORECASE)
        # Remove date words
        description = re.sub(r'\b(today|yesterday|tomorrow)\b', '', description, flags=re.IGNORECASE)
        description = description.strip()
        
        # If description is too short, try to extract the main action
        if not description or len(description) < 3:
            # Fallback: extract after common verbs
            match = re.search(r'(went\s+to|did|studied|logged|completed)\s+(.+)', text_lower)
            if match:
                description = match.group(2)
                description = re.sub(r'\b(today|yesterday|tomorrow)\b', '', description, flags=re.IGNORECASE)
                description = description.strip()
        
        if not description or len(description) < 3:
            return "I couldn't understand what you did. Please try again."
        
        self.memory.add_event(description, date)
        
        # Format response naturally
        if description.startswith("the "):
            response = f"Noted. I've recorded that you went {description}."
        elif any(word in description.lower() for word in ["gym", "store", "park", "restaurant"]):
            response = f"Noted. I've recorded that you went to {description}."
        else:
            response = f"Noted. I've recorded that you {description}."
        
        if any(word in text_lower for word in ["gym", "workout", "exercise", "trained", "ran", "jogged"]):
            self.last_action = "workout_detected"
            self.intent_ahead.track_action("workout_detected")
            
            suggestion = self._get_proactive_suggestion()
            if suggestion:
                response += f" {suggestion}"
        
        return response
    
    def _handle_timeline_query(self, user_input: str) -> str:
        """Handle timeline queries"""
        from utils.memory_gateways import summarize_period
        summary = summarize_period()
        
        if summary["total_events"] == 0:
            return "I don't have any timeline entries for the recent period."
        
        response = f"Here's a summary of the last 30 days: {summary['total_events']} events recorded. "
        if summary["top_types"]:
            response += f"Most common: {', '.join(summary['top_types'][:3])}."
        
        return response
    
    def _handle_daily_briefing(self, user_input: str = "") -> str:
        """Handle daily briefing request (optionally for a specific date) using SQLite reminder system"""
        from core.reminder_manager import get_reminder_manager
        from core.time_parser import TimeParser
        from datetime import datetime, timedelta, date
        
        reminder_manager = get_reminder_manager()
        time_parser = TimeParser()
        
        # Parse target date from user input
        target_date = datetime.now().date()  # Default to today
        
        if user_input:
            text_lower = user_input.lower()
            
            # Check for specific date mentions
            if "tomorrow" in text_lower:
                target_date = (datetime.now() + timedelta(days=1)).date()
            elif "yesterday" in text_lower:
                target_date = (datetime.now() - timedelta(days=1)).date()
            elif "monday" in text_lower or "tuesday" in text_lower or "wednesday" in text_lower or \
                 "thursday" in text_lower or "friday" in text_lower or "saturday" in text_lower or \
                 "sunday" in text_lower:
                # Try to parse weekday
                try:
                    parsed_dt = time_parser.parse_natural_time(user_input)
                    if parsed_dt:
                        target_date = parsed_dt.date()
                except:
                    pass
            else:
                # Try to parse any date mentioned
                try:
                    parsed_dt = time_parser.parse_natural_time(user_input)
                    if parsed_dt:
                        target_date = parsed_dt.date()
                except:
                    pass
        
        # Get reminders for the target date using reminder manager
        target_start = datetime.combine(target_date, datetime.min.time())
        target_end = target_start + timedelta(days=1)
        
        try:
            # Access the database through reminder manager
            import sqlite3
            from pathlib import Path
            DB_DIR = Path(__file__).parent.parent / "data"
            DB_PATH = DB_DIR / "reminders.db"
            
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, text, remind_time, status
                FROM reminders
                WHERE remind_time >= ? AND remind_time < ? AND status = 'pending'
                ORDER BY remind_time ASC
            """, (target_start.isoformat(), target_end.isoformat()))
            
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
        except Exception as e:
            print(f"[ERROR] Failed to fetch reminders for briefing: {e}")
            reminders = []
        
        # Format briefing response
        if target_date == datetime.now().date():
            date_label = "today"
        elif target_date == (datetime.now() + timedelta(days=1)).date():
            date_label = "tomorrow"
        else:
            date_label = target_date.strftime("%B %d, %Y")
        
        if not reminders:
            return f"You have no reminders scheduled for {date_label}."
        
        # Format reminders nicely
        if len(reminders) == 1:
            reminder = reminders[0]
            time_str = reminder['remind_time'].strftime("%I:%M %p")
            return f"You have one reminder for {date_label}: {reminder['text']} at {time_str}."
        
        # Multiple reminders
        response_parts = [f"You have {len(reminders)} reminders for {date_label}:"]
        
        for reminder in reminders:
            time_str = reminder['remind_time'].strftime("%I:%M %p")
            response_parts.append(f"• {reminder['text']} at {time_str}")
        
        return " ".join(response_parts)
    
    def _handle_past_recall(self, user_input: str) -> str:
        """Handle past recall request"""
        text_lower = user_input.lower()
        date = None
        
        if "yesterday" in text_lower:
            date = "yesterday"
        elif "today" in text_lower:
            date = "today"
        elif "monday" in text_lower:
            date = "monday"
        elif "tuesday" in text_lower:
            date = "tuesday"
        elif "wednesday" in text_lower:
            date = "wednesday"
        elif "thursday" in text_lower:
            date = "thursday"
        elif "friday" in text_lower:
            date = "friday"
        elif "saturday" in text_lower:
            date = "saturday"
        elif "sunday" in text_lower:
            date = "sunday"
        
        if not date:
            date = "yesterday"
        
        recall = self.memory.get_past_recall(date)
        return recall
    
    def _handle_time(self) -> str:
        """Get current time"""
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        return f"The current time is {current_time}."
    
    def _handle_date(self) -> str:
        """Get current date"""
        current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
        return f"Today is {current_date}."
    
    def _handle_weather(self) -> str:
        """Get weather information"""
        try:
            from config import DEFAULT_CITY
            weather = get_weather(DEFAULT_CITY)
            return weather
        except Exception as e:
            return f"Weather information is currently unavailable. {str(e)}"
    
    def _handle_app_launch(self, user_input: str) -> str:
        """Handle app launching requests"""
        text_lower = user_input.lower()
        
        apps = {
            "youtube": "https://youtube.com",
            "whatsapp": "https://web.whatsapp.com",
            "gmail": "https://gmail.com",
            "email": "https://gmail.com",
            "spotify": "spotify://",
            "chrome": "chrome://",
            "browser": "https://google.com",
            "calculator": "calc.exe"
        }
        
        for app_name, app_path in apps.items():
            if app_name in text_lower:
                try:
                    if app_path.endswith(".exe"):
                        import subprocess
                        subprocess.Popen([app_path])
                    else:
                        webbrowser.open(app_path)
                    return f"Opening {app_name}."
                except Exception as e:
                    return f"Could not open {app_name}: {str(e)}"
        
        return "I don't know how to open that. Try 'open youtube' or 'open browser'."
    
    def _handle_question(self, user_input: str) -> str:
        """Handle general knowledge questions using Ollama"""
        import requests
        
        OLLAMA_URL = "http://localhost:11434"
        OLLAMA_TIMEOUT = 10.0  # Timeout for API requests in seconds
        OLLAMA_HEALTH_TIMEOUT = 2.0  # Timeout for health check
        
        # Check if Ollama is available (graceful fallback)
        try:
            health_response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=OLLAMA_HEALTH_TIMEOUT)
            if health_response.status_code != 200:
                # Ollama not available, return helpful default
                return "That's an interesting question. I'm here to help with time, weather, reminders, and managing your schedule. For complex questions, make sure Ollama is running on localhost:11434."
        except requests.exceptions.Timeout:
            # Ollama health check timeout
            return "I can't connect to Ollama right now. Make sure Ollama is running on localhost:11434. You can still ask me about time, weather, reminders, and your schedule!"
        except requests.exceptions.ConnectionError:
            # Ollama not running
            return "I can't connect to Ollama right now. Make sure Ollama is running on localhost:11434. You can still ask me about time, weather, reminders, and your schedule!"
        except Exception as e:
            # Other connection errors
            print(f"Ollama health check error: {e}")
            return "That's an interesting question. I'm here to help with time, weather, reminders, and managing your schedule. For complex questions, make sure Ollama is running on localhost:11434."
        
        # Dynamically get available models from Ollama
        available_models = []
        try:
            tags_response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=OLLAMA_HEALTH_TIMEOUT)
            if tags_response.status_code == 200:
                tags_data = tags_response.json()
                models = tags_data.get("models", [])
                # Extract model names and sort by size (smaller first for faster responses)
                available_models = [model.get("name", "") for model in models if model.get("name")]
                # Prefer smaller models (containing "1b", "mini", "small" in name)
                available_models.sort(key=lambda x: (
                    0 if any(keyword in x.lower() for keyword in ["1b", "mini", "small"]) else 1,
                    x
                ))
        except Exception as e:
            print(f"Error fetching Ollama models: {e}")
            # Fallback: if we can't get models, try common small models
            available_models = ["llama3.2:1b", "gemma2:2b", "orca-mini"]
        
        if not available_models:
            # No models available, fallback message
            return "I can't find any available Ollama models. Please install at least one model in Ollama. You can still ask me about time, weather, reminders, and your schedule!"
        
        # Build prompt for answering the question
        prompt = f"""You are VARIX, a helpful personal assistant. Answer this question clearly and concisely in 1-2 sentences.

Question: {user_input}

Answer:"""
        
        # Try each available model until one works
        last_error = None
        for model_name in available_models:
            try:
                # Call Ollama API with timeout handling
                response = requests.post(
                    f"{OLLAMA_URL}/api/generate",
                    json={
                        "model": model_name,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.7,
                            "num_predict": 100,  # Keep responses brief
                        }
                    },
                    timeout=OLLAMA_TIMEOUT
                )
                
                if response.status_code == 200:
                    try:
                        result = response.json()
                        answer = result.get("response", "").strip()
                        
                        # Clean up response
                        if answer:
                            # Remove any extra formatting
                            answer = answer.replace("**", "").replace("*", "")
                            answer = ''.join(char for char in answer if ord(char) < 128)  # Remove emojis
                            answer = answer.strip()
                            
                            # Limit length
                            if len(answer) > 300:
                                answer = answer[:300].rsplit('.', 1)[0] + '.'
                            
                            if answer:
                                return answer
                    except (KeyError, ValueError) as e:
                        # JSON parsing error
                        print(f"Error parsing Ollama response: {e}")
                        last_error = "Invalid response format"
                        continue  # Try next model
                else:
                    # Store error for fallback message
                    try:
                        error_data = response.json()
                        last_error = error_data.get("error", f"HTTP {response.status_code}")
                    except:
                        last_error = f"HTTP {response.status_code}"
                    continue  # Try next model
                    
            except requests.exceptions.Timeout:
                last_error = "timeout"
                continue  # Try next model
            except requests.exceptions.ConnectionError:
                last_error = "connection error"
                continue  # Try next model
            except Exception as e:
                last_error = str(e)
                continue  # Try next model
        
        # All models failed, return helpful message
        if "memory" in str(last_error).lower() or "out of memory" in str(last_error).lower():
            return "I'd love to answer that, but I need more system memory to run the AI model. Try asking about time, weather, or setting reminders instead!"
        elif "timeout" in str(last_error).lower():
            return "I'm taking too long to respond. Please try a simpler question or check if Ollama is running properly."
        else:
            return "I'm having trouble processing that question right now. I can still help with time, weather, reminders, and your schedule though!"
    
    def _extract_and_record_timeline(self, user_input: str):
        """Extract and record timeline entry from user input"""
        text_lower = user_input.lower()
        event_type = "general"
        importance = "normal"
        
        if "gym" in text_lower or "workout" in text_lower:
            event_type = "gym"
            importance = "high"
            self.context_engine.record_activity("gym", intensity="high")
        elif "study" in text_lower or "studied" in text_lower:
            event_type = "study"
            importance = "high"
            subject_match = re.search(r'studied\s+(\w+)', text_lower)
            focus = subject_match.group(1) if subject_match else "general"
            self.context_engine.record_work_study(focus)
        elif "travel" in text_lower or "went to" in text_lower:
            event_type = "travel"
        
        description = user_input
        description = re.sub(r'^\s*(i\s+)?(went|did|studied|logged|completed)\s+', '', description, flags=re.IGNORECASE)
        description = description.strip()
        
        if description:
            from utils.memory_gateways import store_event
            store_event(event_type, description, importance=importance)
