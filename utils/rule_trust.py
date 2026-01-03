"""
VARIX Trust-Based Rule Persistence
Handles user consent for rule persistence, temporary rules, and forget commands
"""

from typing import Optional, Dict
from utils.memory_db import get_memory_db
from utils.memory_gateways import (
    create_rule, add_rule_condition, add_rule_action, 
    deactivate_rule, get_active_rules
)


# Pending rule storage (rules waiting for user consent)
_pending_rule: Optional[Dict] = None


def create_pending_rule(
    name: str,
    description: str,
    conditions: list,
    actions: list,
    priority: str = "medium",
    weight: float = 0.5
) -> Dict:
    """
    Create a temporary rule pending user consent
    
    Args:
        name: Rule name
        description: Rule description
        conditions: List of condition dicts [{"condition_type": str, "condition_value": str, "operator": str}, ...]
        actions: List of action dicts [{"action_type": str, "action_value": str}, ...]
        priority: Priority level ("low", "medium", "high")
        weight: Initial weight (0.0 - 1.0)
        
    Returns:
        Pending rule dictionary
    """
    global _pending_rule
    
    _pending_rule = {
        "name": name,
        "description": description,
        "conditions": conditions,
        "actions": actions,
        "priority": priority,
        "weight": weight
    }
    
    return _pending_rule


def get_pending_rule() -> Optional[Dict]:
    """Get the current pending rule waiting for consent"""
    global _pending_rule
    return _pending_rule


def clear_pending_rule():
    """Clear the pending rule"""
    global _pending_rule
    _pending_rule = None


def ask_for_consent() -> str:
    """
    Ask user for consent to persist a rule
    
    Returns:
        Consent question string: "Do you want me to remember this pattern?"
    """
    return "Do you want me to remember this pattern?"


def persist_rule_with_consent() -> Optional[Dict]:
    """
    Persist the pending rule after user consent
    
    This function:
    1. Takes the pending rule
    2. Creates it in the database
    3. Adds conditions and actions
    4. Clears pending rule
    5. Returns the persisted rule info
    
    Returns:
        Dictionary with rule_id and confirmation message, or None if no pending rule
    """
    global _pending_rule
    
    if not _pending_rule:
        return None
    
    try:
        # Create rule in database
        rule_id = create_rule(
            name=_pending_rule["name"],
            description=_pending_rule.get("description"),
            priority=_pending_rule["priority"],
            weight=_pending_rule["weight"]
        )
        
        # Add conditions
        for condition in _pending_rule["conditions"]:
            add_rule_condition(
                rule_id=rule_id,
                condition_type=condition["condition_type"],
                condition_value=condition["condition_value"],
                operator=condition.get("operator", "equals")
            )
        
        # Add actions
        for idx, action in enumerate(_pending_rule["actions"]):
            add_rule_action(
                rule_id=rule_id,
                action_type=action["action_type"],
                action_value=action["action_value"],
                execution_order=idx
            )
        
        rule_name = _pending_rule["name"]
        clear_pending_rule()
        
        return {
            "rule_id": rule_id,
            "rule_name": rule_name,
            "message": f"I'll remember this pattern: '{rule_name}'."
        }
    except Exception as e:
        print(f"ERROR: Failed to persist rule: {e}")
        clear_pending_rule()
        return None


def reject_rule_consent() -> str:
    """
    Reject consent for pending rule (makes it temporary, doesn't persist)
    
    Returns:
        Confirmation message
    """
    global _pending_rule
    
    if _pending_rule:
        clear_pending_rule()
        return "Got it. I won't remember that pattern."
    
    return "There's no pattern waiting for confirmation."


def handle_consent_response(user_input: str) -> Optional[str]:
    """
    Handle user's consent response (yes/no)
    
    Args:
        user_input: User's response to consent question
        
    Returns:
        Confirmation message or None if not a consent response
    """
    text_lower = user_input.lower().strip()
    
    # Acceptance patterns
    accept_patterns = [
        "yes", "yeah", "yep", "sure", "ok", "okay", "alright", 
        "remember", "save", "keep", "store"
    ]
    
    # Rejection patterns
    reject_patterns = [
        "no", "nope", "don't", "dont", "not", "skip", "cancel", "forget"
    ]
    
    # Check for acceptance
    for pattern in accept_patterns:
        if pattern in text_lower:
            result = persist_rule_with_consent()
            if result:
                return result["message"]
            return "I'll remember that pattern."
    
    # Check for rejection
    for pattern in reject_patterns:
        if pattern in text_lower:
            return reject_rule_consent()
    
    # Not a consent response
    return None


def handle_remember_command(user_input: str) -> Optional[str]:
    """
    Handle "remember this" command to trigger rule creation and consent flow
    
    This function detects "remember this" commands and indicates that a pattern
    should be remembered. The actual rule creation should be done by calling
    create_pending_rule() first, then this function will ask for consent.
    
    Args:
        user_input: User input text
        
    Returns:
        Consent question if "remember this" detected, None otherwise
    """
    text_lower = user_input.lower().strip()
    
    # Check for "remember this" command
    remember_phrases = ["remember this", "remember that", "remember it"]
    if any(phrase in text_lower for phrase in remember_phrases):
        # If there's already a pending rule, ask for consent
        if is_consent_required():
            return ask_for_consent()
        # Otherwise, indicate that a pattern should be created first
        return "I need to identify the pattern first. Can you tell me what to remember?"
    
    return None


def handle_forget_rule_command(user_input: str) -> Optional[str]:
    """
    Handle forget/delete rule command
    
    This function:
    1. Detects forget commands in user input
    2. Finds matching rules by name/description
    3. Deletes rule AND all associated feedback
    4. Returns confirmation message
    
    Args:
        user_input: User input text
        
    Returns:
        Confirmation message or None if not a forget command
    """
    text_lower = user_input.lower().strip()
    
    # Check if this is a forget command
    forget_keywords = ["forget", "delete", "remove", "erase"]
    if not any(keyword in text_lower for keyword in forget_keywords):
        return None
    
    # Handle "don't remember this" - reject pending rule
    if any(phrase in text_lower for phrase in ["don't remember", "dont remember", "not remember"]):
        if is_consent_required():
            return reject_rule_consent()
        return "There's no pattern waiting to be remembered."
    
    # Get all active rules
    active_rules = get_active_rules()
    
    if not active_rules:
        return "I don't have any rules stored to forget."
    
    # Try to match rule name/description in user input
    matching_rules = []
    
    for rule in active_rules:
        rule_name = rule.get("name", "").lower()
        rule_desc = rule.get("description", "").lower()
        
        # Extract words from rule name
        name_words = rule_name.replace("_", " ").split()
        
        # Check if any word from rule name appears in user input
        if any(word in text_lower for word in name_words if len(word) > 2):
            matching_rules.append(rule)
        # Check if description keywords match
        elif rule_desc and any(word in text_lower for word in rule_desc.split() if len(word) > 2):
            matching_rules.append(rule)
    
    # Handle "forget that" or "forget this" (clear pending rule)
    if any(phrase in text_lower for phrase in ["forget that", "forget this", "forget it", "delete that", "remove that"]):
        if get_pending_rule():
            clear_pending_rule()
            return "Got it. I won't remember that pattern."
        return "There's no pending pattern to forget."
    
    # If exactly one match, delete it
    if len(matching_rules) == 1:
        rule = matching_rules[0]
        rule_id = rule["id"]
        rule_name = rule.get("name", "pattern")
        
        # Delete rule and all associated data (CASCADE should handle feedback)
        db = get_memory_db()
        conn = db._get_connection()
        cursor = conn.cursor()
        
        try:
            # Delete rule (CASCADE will delete conditions, actions, and feedback)
            cursor.execute("DELETE FROM rules WHERE id = ?", (rule_id,))
            deleted = cursor.rowcount > 0
            
            conn.commit()
            conn.close()
            
            if deleted:
                return f"Got it. I've forgotten the '{rule_name}' pattern and all related feedback."
            else:
                return "I couldn't find that pattern to forget."
        except Exception as e:
            conn.close()
            print(f"ERROR: Failed to delete rule: {e}")
            return "I encountered an error while trying to forget that pattern."
    
    # Multiple matches or no matches
    if len(matching_rules) > 1:
        rule_names = [r.get("name", "unknown") for r in matching_rules[:5]]
        return f"I found multiple patterns. Which one would you like me to forget? {', '.join(rule_names)}"
    
    return "I don't have that pattern stored. Which rule would you like me to forget?"


def is_consent_required() -> bool:
    """
    Check if there's a pending rule waiting for consent
    
    Returns:
        True if consent is required, False otherwise
    """
    return get_pending_rule() is not None

