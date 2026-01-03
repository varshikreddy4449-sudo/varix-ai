"""
VARIX Memory Gateways
Clean backend functions for memory operations
These are the official APIs for storing and retrieving memory
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta
from utils.memory_db import get_memory_db

def store_event(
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
    db = get_memory_db()
    return db.store_event(event_type, description, event_date, importance, metadata)

def fetch_events_by_date(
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
    db = get_memory_db()
    return db.fetch_events_by_date(start_date, end_date, event_type)

def summarize_period(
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
    db = get_memory_db()
    return db.summarize_period(start_date, end_date)

def store_context_signal(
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
    db = get_memory_db()
    return db.store_context_signal(signal_type, value, text_value, signal_date, metadata)

def fetch_context_signals(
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
    db = get_memory_db()
    return db.fetch_context_signals(signal_type, start_date, end_date)

def get_recent_sleep(days: int = 7) -> Optional[float]:
    """
    Get average sleep over recent days
    
    Args:
        days: Number of days to look back
        
    Returns:
        Average sleep hours or None
    """
    db = get_memory_db()
    return db.get_recent_sleep(days)

def get_recent_activity(days: int = 2) -> List[Dict]:
    """
    Get recent activity signals
    
    Args:
        days: Number of days to look back
        
    Returns:
        List of activity signals
    """
    db = get_memory_db()
    return db.get_recent_activity(days)

def create_rule(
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
    db = get_memory_db()
    return db.create_rule(name, description, priority, weight)

def add_rule_condition(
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
    db = get_memory_db()
    return db.add_rule_condition(rule_id, condition_type, condition_value, operator)

def add_rule_action(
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
    db = get_memory_db()
    return db.add_rule_action(rule_id, action_type, action_value, execution_order)

def get_active_rules() -> List[Dict]:
    """
    Get all active rules with their conditions and actions
    
    Returns:
        List of rule dictionaries with nested conditions and actions
    """
    db = get_memory_db()
    return db.get_active_rules()

def deactivate_rule(rule_id: int) -> bool:
    """
    Deactivate a rule (set is_active to 0)
    
    Args:
        rule_id: Rule ID to deactivate
        
    Returns:
        True if rule was deactivated, False if rule not found
    """
    db = get_memory_db()
    return db.deactivate_rule(rule_id)

def delete_rule(rule_id: int) -> bool:
    """
    Delete a rule and all its related data (conditions, actions, feedback)
    Uses CASCADE DELETE via foreign key constraints
    
    Args:
        rule_id: Rule ID to delete
        
    Returns:
        True if rule was deleted, False if rule not found
    """
    db = get_memory_db()
    return db.delete_rule(rule_id)

