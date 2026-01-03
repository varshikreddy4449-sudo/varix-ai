"""
VARIX Rule Decay Logic
Handles automatic decay of unused rules and deactivation of low-weight rules
"""

from datetime import datetime, timedelta
from typing import List, Dict
from utils.memory_db import get_memory_db
from utils.memory_gateways import deactivate_rule


# Decay parameters
DAYS_BEFORE_DECAY = 7  # Rules must be unused for this many days before decay starts
DECAY_PER_WEEK = 0.02  # Weight reduction per week of non-use
DEACTIVATE_THRESHOLD = 0.3  # Deactivate rules with weight below this


def calculate_decay_days(last_used_at: str = None) -> int:
    """
    Calculate days since last use
    
    Args:
        last_used_at: Timestamp string (ISO format or SQLite format) or None
        
    Returns:
        Number of days since last use, or 999 if never used
    """
    if not last_used_at:
        return 999  # Never used = very old
    
    try:
        # Try parsing SQLite timestamp format (YYYY-MM-DD HH:MM:SS)
        if " " in str(last_used_at) and "T" not in str(last_used_at):
            last_used = datetime.strptime(str(last_used_at), "%Y-%m-%d %H:%M:%S")
        # Try ISO format (YYYY-MM-DDTHH:MM:SS)
        elif "T" in str(last_used_at):
            parts = str(last_used_at).replace("Z", "").split("+")
            last_used = datetime.fromisoformat(parts[0])
        # Try date-only format (YYYY-MM-DD)
        else:
            last_used = datetime.strptime(str(last_used_at), "%Y-%m-%d")
        
        days_since = (datetime.now() - last_used).days
        return max(0, days_since)  # Ensure non-negative
    except (ValueError, AttributeError, TypeError):
        # If parsing fails, treat as never used
        return 999


def apply_rule_decay(days_threshold: int = DAYS_BEFORE_DECAY) -> Dict:
    """
    Apply decay to unused rules
    
    Process:
    1. Find active rules unused for >= days_threshold days
    2. Calculate decay amount based on days since last use
    3. Reduce rule weights
    4. Deactivate rules with weight < DEACTIVATE_THRESHOLD
    
    Args:
        days_threshold: Minimum days of non-use before decay starts
        
    Returns:
        Dictionary with decay statistics:
        - rules_decayed: Number of rules that had decay applied
        - rules_deactivated: Number of rules deactivated
        - total_weight_reduction: Total weight reduction applied
    """
    db = get_memory_db()
    conn = db._get_connection()
    cursor = conn.cursor()
    
    # Get all active rules (we'll filter by last_used_at in Python for flexibility)
    # Note: SQLite doesn't support NULLS LAST, so we handle NULLs in Python
    cursor.execute("""
        SELECT id, name, weight, last_used_at, is_active
        FROM rules
        WHERE is_active = 1
        ORDER BY last_used_at ASC
    """)
    
    rows = cursor.fetchall()
    rules_to_decay = []
    
    # Filter rules by days since last use
    for row in rows:
        days_since = calculate_decay_days(row["last_used_at"])
        
        if days_since >= days_threshold:
            current_weight = float(row["weight"])
            # Only decay rules that are above deactivation threshold
            # (we'll deactivate in a separate step)
            if current_weight >= DEACTIVATE_THRESHOLD:
                rules_to_decay.append({
                    "id": row["id"],
                    "name": row["name"],
                    "weight": current_weight,
                    "days_since": days_since
                })
    
    # Apply decay to each rule
    rules_decayed = 0
    rules_deactivated = 0
    total_weight_reduction = 0.0
    deactivated_rule_ids = set()  # Track deactivated rules to avoid double-counting
    
    for rule in rules_to_decay:
        rule_id = rule["id"]
        current_weight = rule["weight"]
        days_since = rule["days_since"]
        
        # Calculate decay: DECAY_PER_WEEK per week of non-use
        weeks_since_threshold = (days_since - days_threshold) / 7.0
        decay_amount = DECAY_PER_WEEK * max(1, int(weeks_since_threshold))
        
        # Calculate new weight
        new_weight = current_weight - decay_amount
        new_weight = max(0.0, new_weight)  # Clamp to 0.0 minimum
        
        # Only apply decay if it actually reduces weight
        if new_weight < current_weight:
            # Update weight
            cursor.execute("""
                UPDATE rules 
                SET weight = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_weight, rule_id))
            
            weight_reduction = current_weight - new_weight
            total_weight_reduction += weight_reduction
            rules_decayed += 1
            
            # Check if rule should be deactivated
            if new_weight < DEACTIVATE_THRESHOLD:
                deactivate_rule(rule_id)
                deactivated_rule_ids.add(rule_id)
                rules_deactivated += 1
    
    # Also check for rules that should be deactivated (weight < threshold from previous decays)
    cursor.execute("""
        SELECT id, weight
        FROM rules
        WHERE is_active = 1 AND weight < ?
    """, (DEACTIVATE_THRESHOLD,))
    
    rows_to_deactivate = cursor.fetchall()
    for row in rows_to_deactivate:
        rule_id = row["id"]
        if rule_id not in deactivated_rule_ids:
            # Only deactivate if we haven't already done so in the decay loop
            deactivate_rule(rule_id)
            rules_deactivated += 1
    
    conn.commit()
    conn.close()
    
    return {
        "rules_decayed": rules_decayed,
        "rules_deactivated": rules_deactivated,
        "total_weight_reduction": total_weight_reduction
    }


def get_decay_candidates() -> List[Dict]:
    """
    Get list of rules that are candidates for decay
    
    Args:
        None
        
    Returns:
        List of rule dictionaries with decay information
    """
    db = get_memory_db()
    conn = db._get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, name, weight, last_used_at, is_active
        FROM rules
        WHERE is_active = 1
        ORDER BY last_used_at ASC
    """)
    
    rows = cursor.fetchall()
    candidates = []
    
    for row in rows:
        days_since = calculate_decay_days(row["last_used_at"])
        
        if days_since >= DAYS_BEFORE_DECAY:
            current_weight = float(row["weight"])
            weeks_since_threshold = (days_since - DAYS_BEFORE_DECAY) / 7.0
            potential_decay = DECAY_PER_WEEK * max(1, int(weeks_since_threshold))
            new_weight = max(0.0, current_weight - potential_decay)
            
            candidates.append({
                "id": row["id"],
                "name": row["name"],
                "current_weight": current_weight,
                "days_since_last_use": days_since,
                "potential_new_weight": new_weight,
                "would_deactivate": new_weight < DEACTIVATE_THRESHOLD
            })
    
    conn.close()
    return candidates

