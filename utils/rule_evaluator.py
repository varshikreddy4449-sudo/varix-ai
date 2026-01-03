"""
VARIX Rule Condition Evaluator
Evaluates rule conditions against context snapshot
Pure functions with no side effects - debuggable and testable
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
from utils.context_engine import get_context_engine
from utils.memory_gateways import get_active_rules


def evaluate_single_condition(
    condition_type: str,
    condition_value: str,
    operator: str,
    context: Dict
) -> bool:
    """
    Evaluate a single condition against context
    
    Args:
        condition_type: Type of condition (e.g., "sleep_hours", "workout_intensity")
        condition_value: Value to compare against (as string, will be parsed)
        operator: Operator ("=", "<", ">", "IN")
        context: Context snapshot dictionary
        
    Returns:
        True if condition matches, False otherwise
    """
    # Get the actual value from context
    context_value = context.get(condition_type)
    
    # If context value is None, condition fails (unless explicitly checking for None)
    if context_value is None:
        return False
    
    # Normalize operator (accept variations)
    operator = operator.lower().strip()
    if operator in ["equals", "=", "=="]:
        return _evaluate_equals(condition_value, context_value)
    elif operator in ["less_than", "<"]:
        return _evaluate_less_than(condition_value, context_value)
    elif operator in ["greater_than", ">"]:
        return _evaluate_greater_than(condition_value, context_value)
    elif operator in ["in", "contains"]:
        return _evaluate_in(condition_value, context_value)
    else:
        # Unknown operator - fail safely
        return False


def _evaluate_equals(condition_value: str, context_value: Any) -> bool:
    """
    Evaluate equality condition (=)
    
    Args:
        condition_value: Expected value (as string)
        context_value: Actual value from context
        
    Returns:
        True if values match
    """
    # Convert context value to string for comparison
    context_str = str(context_value).lower().strip()
    condition_str = condition_value.lower().strip()
    
    return context_str == condition_str


def _evaluate_less_than(condition_value: str, context_value: Any) -> bool:
    """
    Evaluate less-than condition (<)
    
    Args:
        condition_value: Threshold value (as string, will be parsed as float)
        context_value: Actual value from context (should be numeric)
        
    Returns:
        True if context_value < condition_value
    """
    try:
        threshold = float(condition_value)
        actual = float(context_value)
        return actual < threshold
    except (ValueError, TypeError):
        return False


def _evaluate_greater_than(condition_value: str, context_value: Any) -> bool:
    """
    Evaluate greater-than condition (>)
    
    Args:
        condition_value: Threshold value (as string, will be parsed as float)
        context_value: Actual value from context (should be numeric)
        
    Returns:
        True if context_value > condition_value
    """
    try:
        threshold = float(condition_value)
        actual = float(context_value)
        return actual > threshold
    except (ValueError, TypeError):
        return False


def _evaluate_in(condition_value: str, context_value: Any) -> bool:
    """
    Evaluate IN condition (check if value is in list/collection)
    
    Args:
        condition_value: Comma-separated list of values (as string)
        context_value: Actual value from context (can be single value or list)
        
    Returns:
        True if context_value is in the list of condition_value
    """
    # Parse condition_value as comma-separated list
    condition_values = [v.strip().lower() for v in condition_value.split(",")]
    
    # If context_value is a list, check if any element matches
    if isinstance(context_value, list):
        context_values_lower = [str(v).lower().strip() for v in context_value]
        return any(cv in condition_values for cv in context_values_lower)
    else:
        # Single value - check if it's in the list
        context_str = str(context_value).lower().strip()
        return context_str in condition_values


def evaluate_rule_conditions(
    conditions: List[Dict],
    context: Dict
) -> bool:
    """
    Evaluate all conditions for a rule (AND logic - all must pass)
    
    Args:
        conditions: List of condition dictionaries from database
                   Each dict has: condition_type, condition_value, operator
        context: Context snapshot dictionary
        
    Returns:
        True if ALL conditions match, False otherwise
    """
    if not conditions:
        # No conditions means rule always matches
        return True
    
    # Evaluate each condition - ALL must pass (AND logic)
    for condition in conditions:
        condition_type = condition.get("condition_type")
        condition_value = condition.get("condition_value")
        operator = condition.get("operator", "=")
        
        if not condition_type or condition_value is None:
            # Invalid condition - skip (or fail?)
            continue
        
        # Evaluate this condition
        if not evaluate_single_condition(condition_type, condition_value, operator, context):
            return False  # One condition failed - rule doesn't match
    
    # All conditions passed
    return True


def evaluate_rule_from_db(
    rule_id: int,
    context: Optional[Dict] = None
) -> bool:
    """
    Evaluate a rule from database against current context
    
    Args:
        rule_id: Rule ID to evaluate
        context: Context snapshot (if None, fetches current context)
        
    Returns:
        True if rule conditions match, False otherwise
    """
    from utils.memory_db import get_memory_db
    
    if context is None:
        # Get current context snapshot
        context_engine = get_context_engine()
        context = context_engine.get_context_snapshot()
    
    # Get rule conditions from database
    db = get_memory_db()
    conn = db._get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT condition_type, condition_value, operator
        FROM rule_conditions
        WHERE rule_id = ?
        ORDER BY id
    """, (rule_id,))
    
    conditions = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    # Evaluate all conditions
    return evaluate_rule_conditions(conditions, context)


def get_evaluation_debug_info(
    conditions: List[Dict],
    context: Dict
) -> Dict:
    """
    Get debug information about condition evaluation
    Useful for troubleshooting why rules match or don't match
    
    Args:
        conditions: List of condition dictionaries
        context: Context snapshot
        
    Returns:
        Dictionary with evaluation details for each condition
    """
    debug_info = {
        "context": context,
        "conditions": [],
        "result": True
    }
    
    for condition in conditions:
        condition_type = condition.get("condition_type")
        condition_value = condition.get("condition_value")
        operator = condition.get("operator", "=")
        
        context_value = context.get(condition_type)
        result = evaluate_single_condition(condition_type, condition_value, operator, context)
        
        debug_info["conditions"].append({
            "condition_type": condition_type,
            "condition_value": condition_value,
            "operator": operator,
            "context_value": context_value,
            "result": result
        })
        
        if not result:
            debug_info["result"] = False
    
    return debug_info


# Priority values for ranking
PRIORITY_VALUES = {"low": 1, "medium": 2, "high": 3}


def select_best_rule(context: Optional[Dict] = None) -> Optional[Dict]:
    """
    Select the best matching rule at runtime
    
    Process:
    1. Fetch all active rules from database
    2. Evaluate conditions for each rule
    3. Rank matching rules by: priority → weight → recency
    4. Return ONE rule only (the best match)
    
    Args:
        context: Context snapshot (if None, fetches current context)
        
    Returns:
        Selected rule dictionary (with conditions and actions) or None if no match
    """
    # Get current context if not provided
    if context is None:
        context_engine = get_context_engine()
        context = context_engine.get_context_snapshot()
    
    # Fetch all active rules from database
    active_rules = get_active_rules()
    
    if not active_rules:
        return None  # No active rules
    
    # Evaluate conditions for each rule and collect matching rules
    matching_rules = []
    
    for rule in active_rules:
        conditions = rule.get("conditions", [])
        
        # Evaluate this rule's conditions
        if evaluate_rule_conditions(conditions, context):
            matching_rules.append(rule)
    
    if not matching_rules:
        return None  # No matching rules
    
    # If only one rule matches, return it
    if len(matching_rules) == 1:
        return matching_rules[0]
    
    # Rank matching rules: priority → weight → recency
    def rank_rule(rule: Dict) -> tuple:
        """
        Generate ranking tuple for a rule
        Returns tuple for sorting: (negative priority, negative weight, negative recency)
        Higher values = better rank (so we use negative for descending sort)
        """
        # Priority score (higher priority = better)
        priority = rule.get("priority", "medium")
        priority_score = PRIORITY_VALUES.get(priority.lower(), 1)
        
        # Weight score (higher weight = better)
        weight = float(rule.get("weight", 0.5))
        
        # Recency score (more recent = better)
        last_used_at = rule.get("last_used_at")
        if last_used_at:
            try:
                # Parse SQLite timestamp
                last_used_str = str(last_used_at).strip()
                
                # Try ISO format first (if contains 'T')
                if "T" in last_used_str:
                    # Remove timezone info
                    parts = last_used_str.replace("Z", "").split("+")
                    last_used_str = parts[0]
                    last_used = datetime.fromisoformat(last_used_str)
                else:
                    # SQLite format: YYYY-MM-DD HH:MM:SS or YYYY-MM-DD
                    try:
                        last_used = datetime.strptime(last_used_str, "%Y-%m-%d %H:%M:%S")
                    except ValueError:
                        # Try date-only format
                        last_used = datetime.strptime(last_used_str, "%Y-%m-%d")
                
                days_since = (datetime.now() - last_used).days
                # Recency decays: 1.0 for today, decreasing over time
                recency_score = 1.0 / (1.0 + days_since)
            except (ValueError, AttributeError, TypeError):
                # If parsing fails, treat as never used (high recency)
                recency_score = 1.0
        else:
            # Never used = highest recency score (untested rules get priority)
            recency_score = 1.0
        
        # Return tuple for sorting (negative for descending order)
        return (-priority_score, -weight, -recency_score)
    
    # Sort matching rules by rank (best first)
    matching_rules.sort(key=rank_rule)
    
    # Return the top-ranked rule (only ONE rule)
    return matching_rules[0]

