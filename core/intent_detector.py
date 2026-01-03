"""
core/intent_detector.py
Simple Rule-Based Intent Detection for Reminder Commands
Detects: ADD_REMINDER, QUERY_TODAY, CONFIRMATION (yes/no)
"""

import re
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from enum import Enum


class IntentType(Enum):
    """Types of intents we can detect"""
    ADD_REMINDER = "add_reminder"
    QUERY_TODAY = "query_today"
    CONFIRMATION_YES = "confirmation_yes"
    CONFIRMATION_NO = "confirmation_no"
    UNKNOWN = "unknown"


class IntentDetector:
    """Detects user intent from text input"""
    
    # Keywords for reminder creation
    REMINDER_KEYWORDS = [
        "remind", "reminder", "remind me", "set reminder",
        "schedule", "alert", "alarm", "notify"
    ]
    
    # Keywords for querying today's tasks
    QUERY_KEYWORDS = [
        "what tasks", "what do i have", "daily briefing", "briefing",
        "tasks today", "reminders today", "what's today", "today's tasks"
    ]
    
    # Confirmation patterns
    YES_PATTERNS = [
        r"\byes\b", r"\byeah\b", r"\byep\b", r"\bsure\b",
        r"\bokay\b", r"\bok\b", r"\bya\b", r"\bdefinitely\b",
        r"\bof course\b", r"\bplease\b", r"\bdo it\b"
    ]
    
    NO_PATTERNS = [
        r"\bno\b", r"\bnope\b", r"\bnah\b", r"\bdon't\b",
        r"\bnot\b", r"\bnever\b", r"\bcancel\b", r"\bskip\b"
    ]
    
    # Time patterns
    TIME_PATTERNS = [
        r"(\d{1,2}):(\d{2})\s*(am|pm)",  # 1:20 pm, 13:30
        r"(\d{1,2})\s*(am|pm)",  # 1 pm, 2 am
        r"at\s+(\d{1,2}):(\d{2})",  # at 13:20
        r"(\d{1,2}):(\d{2})",  # 13:20
    ]
    
    # Date patterns
    DATE_PATTERNS = [
        r"\btoday\b",
        r"\btomorrow\b",
        r"\btonight\b",
        r"\bthis evening\b",
        r"\bthis afternoon\b",
        r"\bthis morning\b",
    ]
    
    def detect(self, text: str) -> Dict:
        """
        Detect intent from user text
        
        Args:
            text: User's input text
            
        Returns:
            Dict with keys:
                - intent: IntentType enum
                - confidence: float (0.0-1.0)
                - data: Optional dict with extracted data (for ADD_REMINDER)
        """
        text_lower = text.lower().strip()
        
        # Check for query intent
        if any(keyword in text_lower for keyword in self.QUERY_KEYWORDS):
            return {
                'intent': IntentType.QUERY_TODAY,
                'confidence': 0.9,
                'data': None
            }
        
        # Check for confirmation
        yes_match = any(re.search(pattern, text_lower, re.IGNORECASE) for pattern in self.YES_PATTERNS)
        no_match = any(re.search(pattern, text_lower, re.IGNORECASE) for pattern in self.NO_PATTERNS)
        
        if yes_match and not no_match:
            return {
                'intent': IntentType.CONFIRMATION_YES,
                'confidence': 0.9,
                'data': None
            }
        
        if no_match:
            return {
                'intent': IntentType.CONFIRMATION_NO,
                'confidence': 0.9,
                'data': None
            }
        
        # Check for reminder creation
        if any(keyword in text_lower for keyword in self.REMINDER_KEYWORDS):
            # Try to extract reminder data
            reminder_data = self._extract_reminder_data(text)
            
            # Fail safely: if data extraction failed or validation failed, lower confidence
            if reminder_data:
                confidence = 0.8  # Good extraction with validation passed
            else:
                confidence = 0.3  # Low confidence - extraction failed or validation failed
            
            return {
                'intent': IntentType.ADD_REMINDER,
                'confidence': confidence,
                'data': reminder_data
            }
        
        # Unknown intent
        return {
            'intent': IntentType.UNKNOWN,
            'confidence': 0.0,
            'data': None
        }
    
    def _extract_reminder_data(self, text: str) -> Optional[Dict]:
        """
        Extract reminder text, date, and time from user input
        Uses natural language time parsing with validation
        
        Args:
            text: User's reminder command
            
        Returns:
            Dict with keys: 'text', 'date', 'time', 'datetime' (if all found and valid)
            Or None if extraction fails or validation fails
        """
        # Import time parser
        from core.time_parser import get_time_parser
        time_parser = get_time_parser()
        
        # Try natural language parsing first
        parsed_datetime = time_parser.parse_natural_time(text)
        
        if parsed_datetime:
            # Validate parsed datetime
            if not self._validate_datetime(parsed_datetime):
                # Validation failed - return None (fail safely)
                return None
            
            # Successfully parsed and validated time - extract reminder text
            reminder_text = self._extract_reminder_text(text)
            
            # Clean reminder text to remove artifacts
            reminder_text = self._clean_reminder_text(reminder_text)
            
            # Validate reminder text is not empty or too short
            if not reminder_text or len(reminder_text.strip()) < 2:
                # Text extraction failed or produced invalid result
                return None
            
            return {
                'text': reminder_text,
                'datetime': parsed_datetime,
                'date': parsed_datetime.date(),
                'time': parsed_datetime.strftime("%H:%M")
            }
        
        # Fallback: Try old pattern-based extraction for explicit times
        text_lower = text.lower()
        
        # Extract explicit time patterns (e.g., "1:20 pm")
        time_match = None
        hour = None
        minute = 0
        am_pm = None
        
        for pattern in self.TIME_PATTERNS:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                time_match = match
                groups = match.groups()
                
                if len(groups) >= 2:
                    hour = int(groups[0])
                    if len(groups) >= 3 and groups[2]:
                        minute = int(groups[1])
                        am_pm = groups[2].lower()
                    elif len(groups) >= 2 and groups[1] in ['am', 'pm']:
                        am_pm = groups[1].lower()
                break
        
        # If we found explicit time, use it
        if hour is not None:
            target_date = datetime.now().date()
            if "tomorrow" in text_lower:
                target_date = (datetime.now() + timedelta(days=1)).date()
            
            # Convert 12-hour to 24-hour format
            if am_pm == "pm" and hour != 12:
                hour += 12
            elif am_pm == "am" and hour == 12:
                hour = 0
            
            try:
                remind_datetime = datetime.combine(target_date, datetime.min.time().replace(hour=hour, minute=minute))
            except ValueError:
                return None
            
            # Validate parsed datetime
            if not self._validate_datetime(remind_datetime):
                # Validation failed - return None (fail safely)
                return None
            
            reminder_text = self._extract_reminder_text(text, time_match)
            
            # Clean reminder text to remove artifacts
            reminder_text = self._clean_reminder_text(reminder_text)
            
            # Validate reminder text is not empty or too short
            if not reminder_text or len(reminder_text.strip()) < 2:
                # Text extraction failed or produced invalid result
                return None
            
            return {
                'text': reminder_text,
                'datetime': remind_datetime,
                'date': target_date,
                'time': f"{hour:02d}:{minute:02d}"
            }
        
        # Could not extract time
        return None
    
    def _validate_datetime(self, dt: datetime) -> bool:
        """
        Validate parsed datetime to prevent bad reminders
        
        Args:
            dt: Parsed datetime object
            
        Returns:
            True if valid, False if invalid (past time or unrealistic future)
        """
        now = datetime.now()
        
        # Check 1: No past times (reject times more than 1 minute in the past to allow for small clock drift)
        if dt < (now - timedelta(minutes=1)):
            return False
        
        # Check 2: No unrealistic future dates (more than 1 year in the future)
        max_future = now + timedelta(days=365)
        if dt > max_future:
            return False
        
        return True
    
    def _clean_reminder_text(self, text: str) -> str:
        """
        Clean reminder text to remove artifacts and improve quality
        
        Args:
            text: Raw reminder text
            
        Returns:
            Cleaned reminder text
        """
        if not text:
            return ""
        
        cleaned = text.strip()
        
        # Remove excessive whitespace
        cleaned = re.sub(r"\s+", " ", cleaned)
        
        # Remove leading/trailing punctuation artifacts
        cleaned = re.sub(r"^[,.\-_\s]+|[,.\-_\s]+$", "", cleaned)
        
        # Remove common artifacts from parsing (like leftover "s" from "minutes", "h" from "hours")
        # Only remove if they're isolated (not part of a word)
        cleaned = re.sub(r"\b([a-z])\b\s*$", "", cleaned, flags=re.IGNORECASE)
        
        # Remove numeric artifacts that might be leftover from time parsing
        # (but keep numbers that are part of the reminder text like "call 2 people")
        # Only remove standalone single digits at start/end
        cleaned = re.sub(r"^(\d+)\s+|\s+(\d+)$", "", cleaned)
        
        # Remove common filler words that might be artifacts
        filler_artifacts = ["the", "a", "an", "to", "at", "on", "in", "for"]
        for filler in filler_artifacts:
            # Only remove if standalone word at start or end
            cleaned = re.sub(rf"^{re.escape(filler)}\s+|\s+{re.escape(filler)}$", "", cleaned, flags=re.IGNORECASE)
            cleaned = cleaned.strip()
        
        # Final cleanup: remove any remaining leading/trailing punctuation
        cleaned = re.sub(r"^[,.\-_\s]+|[,.\-_\s]+$", "", cleaned).strip()
        
        return cleaned
    
    def _extract_reminder_text(self, text: str, time_match=None) -> str:
        """
        Extract reminder text by removing time/date keywords
        Improved to handle phrases like "can you remind me about..."
        
        Args:
            text: Original user text
            time_match: Optional regex match object for time pattern
            
        Returns:
            Cleaned reminder text
        """
        reminder_text = text  # Keep original case for better extraction
        
        # Remove time match if provided
        if time_match:
            reminder_text = reminder_text.replace(time_match.group(0), "").strip()
        
        # Remove relative time patterns first (including "in" from "in X minutes")
        relative_patterns = [
            r"in\s+\d+\s+minute", r"in\s+\d+\s+hour", r"in\s+\d+\s+day",
            r"in\s+\d+\s+minutes?", r"in\s+\d+\s+hours?", r"in\s+\d+\s+days?",
            r"\d+\s+minute", r"\d+\s+hour", r"\d+\s+day",
            r"\d+\s+minutes?", r"\d+\s+hours?", r"\d+\s+days?"
        ]
        for pattern in relative_patterns:
            reminder_text = re.sub(pattern, "", reminder_text, flags=re.IGNORECASE)
        
        # Remove date keywords
        date_keywords = [
            "today", "tomorrow", "tonight", "this evening", "this afternoon", 
            "this morning", "day after tomorrow", "next week", "after lunch"
        ]
        for keyword in date_keywords:
            reminder_text = re.sub(rf"\b{re.escape(keyword)}\b", "", reminder_text, flags=re.IGNORECASE)
        
        # Remove common filler phrases at start (order matters - longer first)
        # Handle "can you remind me to/about", "please remind me to/about", etc.
        filler_patterns = [
            r"^(can\s+you\s+)?(please\s+)?remind\s+(me\s+)?(to\s+|about\s+)",
            r"^(please\s+)?remind\s+(me\s+)?(to\s+|about\s+)",
            r"^remind\s+(me\s+)?(to\s+|about\s+)",
            r"^set\s+a?\s*reminder\s+(to\s+|for\s+|about\s+)",
            r"^me\s+to\s+",
            r"^to\s+",
        ]
        for pattern in filler_patterns:
            reminder_text = re.sub(pattern, "", reminder_text, flags=re.IGNORECASE).strip()
        
        # Remove reminder keywords (but only if not already removed)
        for keyword in ["remind", "reminder", "schedule", "alert", "alarm", "notify"]:
            reminder_text = re.sub(rf"\b{re.escape(keyword)}\b", "", reminder_text, flags=re.IGNORECASE)
        
        # Clean up extra spaces
        reminder_text = re.sub(r"\s+", " ", reminder_text).strip()
        
        # Remove leading filler words (but be careful not to remove content)
        leading_fillers = ["the", "a", "an"]
        for filler in leading_fillers:
            # Only remove if it's at the start and followed by space
            reminder_text = re.sub(rf"^{re.escape(filler)}\s+", "", reminder_text, flags=re.IGNORECASE).strip()
        
        # Remove trailing single letters that are likely artifacts (like "s" from "minutes")
        # But only if the text is longer than 3 characters (to avoid removing valid short words)
        if len(reminder_text) > 3:
            reminder_text = re.sub(r"\s+[a-z]\s*$", "", reminder_text, flags=re.IGNORECASE).strip()
        
        # Remove trailing prepositions only if they're isolated
        trailing_preps = ["to", "at", "on", "in", "for", "with", "from"]
        for prep in trailing_preps:
            reminder_text = re.sub(rf"\s+{re.escape(prep)}\s*$", "", reminder_text, flags=re.IGNORECASE).strip()
        
        # Final cleanup
        reminder_text = re.sub(r"\s+", " ", reminder_text).strip()
        
        # Capitalize first letter for better presentation
        if reminder_text:
            reminder_text = reminder_text[0].upper() + reminder_text[1:] if len(reminder_text) > 1 else reminder_text.upper()
        
        if not reminder_text or len(reminder_text.strip()) < 2:
            reminder_text = "Reminder"  # Default if extraction fails
        
        return reminder_text


# Global instance
_intent_detector = None

def get_intent_detector() -> IntentDetector:
    """Get or create global IntentDetector instance"""
    global _intent_detector
    if _intent_detector is None:
        _intent_detector = IntentDetector()
    return _intent_detector

