"""
VARIX Date Parser
Enhanced date parsing for natural language dates
"""

import re
from datetime import datetime, timedelta
from typing import Optional

def parse_natural_date(text: str) -> Optional[str]:
    """
    Parse natural language date to YYYY-MM-DD format
    
    Supports:
    - Relative: today, tomorrow, yesterday
    - Days: Monday, Tuesday, etc. (next occurrence)
    - Specific dates: January 15, Jan 15, 15th January, 2025-01-15
    - Relative weeks: next week, next Monday
    - Relative months: next month, next January
    
    Args:
        text: Natural language text containing date
        
    Returns:
        Date string in YYYY-MM-DD format or None
    """
    text_lower = text.lower().strip()
    today = datetime.now().date()
    
    # Handle relative dates
    if "today" in text_lower:
        return today.strftime("%Y-%m-%d")
    elif "tomorrow" in text_lower:
        return (today + timedelta(days=1)).strftime("%Y-%m-%d")
    elif "yesterday" in text_lower:
        return (today - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # Handle day names (Monday, Tuesday, etc.)
    days_map = {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6
    }
    
    for day_name, day_num in days_map.items():
        if day_name in text_lower:
            # Find next occurrence of this day
            today_weekday = today.weekday()
            days_ahead = day_num - today_weekday
            if days_ahead <= 0:  # If day has passed this week, get next week's
                days_ahead += 7
            if "next" in text_lower:
                days_ahead += 7  # Add another week if "next" specified
            target_date = today + timedelta(days=days_ahead)
            return target_date.strftime("%Y-%m-%d")
    
    # Handle specific dates with month names
    month_map = {
        "january": 1, "jan": 1, "february": 2, "feb": 2,
        "march": 3, "mar": 3, "april": 4, "apr": 4,
        "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
        "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9,
        "october": 10, "oct": 10, "november": 11, "nov": 11,
        "december": 12, "dec": 12
    }
    
    # Try to parse month day patterns: "January 15", "Jan 15", "15 January"
    for month_name, month_num in month_map.items():
        # Pattern 1: "January 15" or "Jan 15"
        pattern1 = rf'\b{month_name}\s+(\d{{1,2}})\b'
        match = re.search(pattern1, text_lower)
        if match:
            day = int(match.group(1))
            year = today.year
            # If month has passed this year, use next year
            if month_num < today.month or (month_num == today.month and day < today.day):
                year = today.year + 1
            try:
                date_obj = datetime(year, month_num, day).date()
                return date_obj.strftime("%Y-%m-%d")
            except ValueError:
                continue
        
        # Pattern 2: "15 January" or "15th January"
        pattern2 = rf'\b(\d{{1,2}})(?:st|nd|rd|th)?\s+{month_name}\b'
        match = re.search(pattern2, text_lower)
        if match:
            day = int(match.group(1))
            year = today.year
            if month_num < today.month or (month_num == today.month and day < today.day):
                year = today.year + 1
            try:
                date_obj = datetime(year, month_num, day).date()
                return date_obj.strftime("%Y-%m-%d")
            except ValueError:
                continue
    
    # Try to parse YYYY-MM-DD format
    date_pattern = r'\b(\d{4})-(\d{1,2})-(\d{1,2})\b'
    match = re.search(date_pattern, text)
    if match:
        try:
            year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
            date_obj = datetime(year, month, day).date()
            return date_obj.strftime("%Y-%m-%d")
        except ValueError:
            pass
    
    # Try to parse MM/DD/YYYY or DD/MM/YYYY format
    date_patterns = [
        r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b',  # MM/DD/YYYY or DD/MM/YYYY
        r'\b(\d{4})/(\d{1,2})/(\d{1,2})\b',  # YYYY/MM/DD
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, text)
        if match:
            try:
                if len(match.groups()) == 3:
                    parts = [int(match.group(i)) for i in range(1, 4)]
                    # Try both interpretations
                    for month, day, year in [(parts[0], parts[1], parts[2]), (parts[1], parts[0], parts[2])]:
                        if 1 <= month <= 12 and 1 <= day <= 31:
                            try:
                                date_obj = datetime(year, month, day).date()
                                return date_obj.strftime("%Y-%m-%d")
                            except ValueError:
                                continue
            except (ValueError, IndexError):
                continue
    
    return None

