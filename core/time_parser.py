"""
core/time_parser.py
Natural Language Time Parsing for VARIX Reminder System
Parses human-like time expressions using dateparser library
"""

from datetime import datetime, timedelta
from typing import Optional, Tuple
import re

try:
    import dateparser
    DATEPARSER_AVAILABLE = True
except ImportError:
    DATEPARSER_AVAILABLE = False
    print("[WARN] dateparser not installed. Install with: pip install dateparser")


class TimeParser:
    """Parses natural language time expressions to datetime objects"""
    
    # Fallback time mappings for common phrases
    TIME_KEYWORDS = {
        "morning": (9, 0),      # 9:00 AM
        "afternoon": (14, 0),   # 2:00 PM
        "evening": (19, 0),     # 7:00 PM
        "night": (21, 0),       # 9:00 PM
        "noon": (12, 0),        # 12:00 PM
        "midnight": (0, 0),     # 12:00 AM
    }
    
    # Relative time patterns (e.g., "in 10 minutes", "in 2 hours")
    RELATIVE_PATTERNS = [
        (r"in\s+(\d+)\s+minute", "minutes"),
        (r"in\s+(\d+)\s+hour", "hours"),
        (r"in\s+(\d+)\s+day", "days"),
        (r"(\d+)\s+minute", "minutes"),
        (r"(\d+)\s+hour", "hours"),
        (r"(\d+)\s+day", "days"),
    ]
    
    def __init__(self):
        """Initialize time parser"""
        self.now = datetime.now
    
    def parse_natural_time(self, text: str, reference_time: Optional[datetime] = None) -> Optional[datetime]:
        """
        Parse natural language time expression to datetime
        
        Args:
            text: User input text containing time expression
            reference_time: Reference time (defaults to now)
            
        Returns:
            datetime object if parsed successfully, None otherwise
        """
        if reference_time is None:
            reference_time = datetime.now()
        
        text_lower = text.lower().strip()
        
        # First, try relative time patterns (e.g., "in 10 minutes")
        relative_time = self._parse_relative_time(text_lower, reference_time)
        if relative_time:
            return relative_time
        
        # Try dateparser if available
        if DATEPARSER_AVAILABLE:
            parsed_time = self._parse_with_dateparser(text, reference_time)
            if parsed_time:
                return parsed_time
        
        # Try fallback keyword-based parsing
        fallback_time = self._parse_fallback_keywords(text_lower, reference_time)
        if fallback_time:
            return fallback_time
        
        # Could not parse
        return None
    
    def _parse_relative_time(self, text_lower: str, reference_time: datetime) -> Optional[datetime]:
        """
        Parse relative time expressions like "in 10 minutes", "in 2 hours"
        
        Args:
            text_lower: Lowercase user text
            reference_time: Reference time to calculate from
            
        Returns:
            datetime or None
        """
        # Check for "in X minutes/hours/days" pattern
        for pattern, unit in self.RELATIVE_PATTERNS:
            match = re.search(pattern, text_lower)
            if match:
                try:
                    value = int(match.group(1))
                    
                    if unit == "minutes":
                        return reference_time + timedelta(minutes=value)
                    elif unit == "hours":
                        return reference_time + timedelta(hours=value)
                    elif unit == "days":
                        return reference_time + timedelta(days=value)
                except (ValueError, IndexError):
                    continue
        
        return None
    
    def _parse_with_dateparser(self, text: str, reference_time: datetime) -> Optional[datetime]:
        """
        Parse using dateparser library
        
        Args:
            text: User input text
            reference_time: Reference time
            
        Returns:
            datetime or None
        """
        if not DATEPARSER_AVAILABLE:
            return None
        
        try:
            # Configure dateparser settings
            settings = {
                'PREFER_DATES_FROM': 'future',  # Prefer future dates
                'RELATIVE_BASE': reference_time,  # Use current time as reference
                'TIMEZONE': 'local',  # Use local timezone
            }
            
            # Try parsing
            parsed = dateparser.parse(text, settings=settings)
            
            if parsed:
                # Ensure it's timezone-aware (convert to naive if needed)
                if parsed.tzinfo is not None:
                    parsed = parsed.replace(tzinfo=None)
                
                # Make sure it's in the future (at least 1 minute from now)
                if parsed < reference_time:
                    # If parsed time is in the past, try adding a day
                    parsed = parsed + timedelta(days=1)
                
                return parsed
            
        except Exception as e:
            print(f"[WARN] dateparser error: {e}")
        
        return None
    
    def _parse_fallback_keywords(self, text_lower: str, reference_time: datetime) -> Optional[datetime]:
        """
        Fallback keyword-based parsing for common phrases
        
        Args:
            text_lower: Lowercase user text
            reference_time: Reference time
            
        Returns:
            datetime or None
        """
        # Handle "after lunch" first (before other time keywords)
        if "after lunch" in text_lower:
            hour, minute = 14, 0  # 2 PM
            target_date = reference_time.date()
            parsed_time = datetime.combine(target_date, datetime.min.time().replace(hour=hour, minute=minute))
            # If it's already past 2 PM, set for tomorrow
            if parsed_time < reference_time:
                parsed_time = parsed_time + timedelta(days=1)
            return parsed_time
        
        # Check for time-of-day keywords
        for keyword, (hour, minute) in self.TIME_KEYWORDS.items():
            if keyword in text_lower:
                # Determine the date
                target_date = reference_time.date()
                
                # Handle "tonight" (today evening)
                if "tonight" in text_lower or "this night" in text_lower:
                    target_date = reference_time.date()
                    hour, minute = 21, 0
                
                # Handle "tomorrow"
                elif "tomorrow" in text_lower:
                    target_date = (reference_time + timedelta(days=1)).date()
                
                # Handle "day after tomorrow"
                elif "day after tomorrow" in text_lower:
                    target_date = (reference_time + timedelta(days=2)).date()
                
                # Handle "next week"
                elif "next week" in text_lower:
                    target_date = (reference_time + timedelta(days=7)).date()
                
                # Create datetime
                parsed_time = datetime.combine(target_date, datetime.min.time().replace(hour=hour, minute=minute))
                
                # If time has passed today, move to tomorrow
                if "tomorrow" not in text_lower and "day after" not in text_lower and "next" not in text_lower:
                    if parsed_time < reference_time:
                        parsed_time = parsed_time + timedelta(days=1)
                
                return parsed_time
        
        return None
    
    def has_time_in_text(self, text: str) -> bool:
        """
        Check if text contains a time expression
        
        Args:
            text: User input text
            
        Returns:
            True if time expression found, False otherwise
        """
        text_lower = text.lower()
        
        # Check for relative time patterns
        for pattern, _ in self.RELATIVE_PATTERNS:
            if re.search(pattern, text_lower):
                return True
        
        # Check for time keywords
        for keyword in self.TIME_KEYWORDS.keys():
            if keyword in text_lower:
                return True
        
        # Check for common time phrases
        time_phrases = [
            "tonight", "tomorrow", "after lunch", "this evening",
            "this afternoon", "this morning", "next week", "day after tomorrow"
        ]
        
        for phrase in time_phrases:
            if phrase in text_lower:
                return True
        
        # Check for explicit time patterns (e.g., "1:20 pm", "at 3 PM")
        time_patterns = [
            r"\d{1,2}:\d{2}",  # 1:20, 13:30
            r"\d{1,2}\s*(am|pm)",  # 1 pm, 2am
            r"at\s+\d{1,2}",  # at 3
        ]
        
        for pattern in time_patterns:
            if re.search(pattern, text_lower):
                return True
        
        # Try dateparser if available
        if DATEPARSER_AVAILABLE:
            try:
                parsed = dateparser.parse(text, settings={'PREFER_DATES_FROM': 'future'})
                if parsed:
                    return True
            except:
                pass
        
        return False


# Global instance
_time_parser = None

def get_time_parser() -> TimeParser:
    """Get or create global TimeParser instance"""
    global _time_parser
    if _time_parser is None:
        _time_parser = TimeParser()
    return _time_parser

def parse_natural_time(text: str, reference_time: Optional[datetime] = None) -> Optional[datetime]:
    """
    Convenience function to parse natural language time
    
    Args:
        text: User input text
        reference_time: Reference time (defaults to now)
        
    Returns:
        datetime or None
    """
    parser = get_time_parser()
    return parser.parse_natural_time(text, reference_time)

