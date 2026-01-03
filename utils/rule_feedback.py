"""
VARIX Rule Feedback Capture
Handles user feedback for rule suggestions and adapts rule weights
"""

from typing import Optional
from utils.memory_db import get_memory_db


# Feedback weight adjustments
FEEDBACK_ACCEPTED = +0.05
FEEDBACK_REJECTED = -0.05
FEEDBACK_IGNORED = -0.02

# Weight bounds
MIN_WEIGHT = 0.0
MAX_WEIGHT = 1.0


def store_rule_feedback(
    rule_id: int,
    feedback_type: str,
    feedback_value: Optional[float] = None,
    feedback_text: Optional[str] = None
) -> int:
    """
    Store feedback for a rule in the database
    
    Args:
        rule_id: Rule ID
        feedback_type: Type of feedback ("accepted", "rejected", "ignored")
        feedback_value: Optional numeric feedback value
        feedback_text: Optional text feedback
        
    Returns:
        Feedback ID
    """
    db = get_memory_db()
    conn = db._get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO rule_feedback (rule_id, feedback_type, feedback_value, feedback_text)
        VALUES (?, ?, ?, ?)
    """, (rule_id, feedback_type, feedback_value, feedback_text))
    
    feedback_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return feedback_id


def update_rule_weight(
    rule_id: int,
    weight_delta: float
) -> bool:
    """
    Update rule weight by delta amount and clamp between MIN_WEIGHT and MAX_WEIGHT
    Also updates last_used_at timestamp
    
    Args:
        rule_id: Rule ID
        weight_delta: Amount to adjust weight (can be positive or negative)
        
    Returns:
        True if rule was updated, False if rule not found
    """
    db = get_memory_db()
    conn = db._get_connection()
    cursor = conn.cursor()
    
    # Get current weight
    cursor.execute("SELECT weight FROM rules WHERE id = ?", (rule_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        return False
    
    current_weight = float(row[0])
    
    # Calculate new weight and clamp
    new_weight = current_weight + weight_delta
    new_weight = max(MIN_WEIGHT, min(MAX_WEIGHT, new_weight))
    
    # Update weight and last_used_at
    cursor.execute("""
        UPDATE rules 
        SET weight = ?, last_used_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (new_weight, rule_id))
    
    updated = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return updated


def capture_rule_feedback(
    rule_id: int,
    feedback_type: str,
    feedback_text: Optional[str] = None
) -> bool:
    """
    Capture user feedback for a rule suggestion
    
    This function:
    1. Stores feedback in rule_feedback table
    2. Updates rule weight based on feedback type
    3. Updates last_used_at timestamp
    
    Args:
        rule_id: Rule ID that was suggested
        feedback_type: "accepted", "rejected", or "ignored"
        feedback_text: Optional text feedback from user
        
    Returns:
        True if feedback was captured successfully, False otherwise
    """
    if feedback_type not in ["accepted", "rejected", "ignored"]:
        return False
    
    # Determine weight adjustment based on feedback type
    weight_adjustment = 0.0
    if feedback_type == "accepted":
        weight_adjustment = FEEDBACK_ACCEPTED
    elif feedback_type == "rejected":
        weight_adjustment = FEEDBACK_REJECTED
    elif feedback_type == "ignored":
        weight_adjustment = FEEDBACK_IGNORED
    
    # Store feedback in database
    try:
        store_rule_feedback(
            rule_id=rule_id,
            feedback_type=feedback_type,
            feedback_value=weight_adjustment,
            feedback_text=feedback_text
        )
        
        # Update rule weight
        update_rule_weight(rule_id, weight_adjustment)
        
        return True
    except Exception as e:
        print(f"ERROR: Failed to capture rule feedback: {e}")
        return False


def detect_feedback_from_input(user_input: str) -> Optional[str]:
    """
    Detect feedback type from user input
    
    Args:
        user_input: User's text input
        
    Returns:
        "accepted", "rejected", or None if no feedback detected
    """
    text_lower = user_input.lower().strip()
    
    # Acceptance patterns
    accept_patterns = [
        "yes", "yeah", "yep", "sure", "ok", "okay", "alright", "sounds good",
        "good", "thanks", "thank you", "correct", "right", "that's right",
        "exactly", "perfect", "great", "i agree", "agreed", "that helped"
    ]
    
    # Rejection patterns
    reject_patterns = [
        "no", "nope", "don't", "dont", "stop", "wrong", "not", "incorrect",
        "that's wrong", "that's not right", "disagree", "i disagree",
        "no thanks", "no thank you", "cancel", "ignore", "skip", "not now"
    ]
    
    # Check for acceptance
    for pattern in accept_patterns:
        if pattern in text_lower:
            return "accepted"
    
    # Check for rejection
    for pattern in reject_patterns:
        if pattern in text_lower:
            return "rejected"
    
    # No clear feedback detected
    return None

