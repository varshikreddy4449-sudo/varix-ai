"""
VARIX Rule Response Integration
Helper functions to integrate rule engine suggestions into responses
Subtle, optional suggestions that don't override user intent
"""

from typing import Optional, Dict, Tuple
from utils.rule_evaluator import select_best_rule


def get_rule_suggestion(weight_threshold: float = 0.3) -> Optional[Dict]:
    """
    Get rule-based suggestion if available
    
    Args:
        weight_threshold: Minimum rule weight to suggest (default 0.3)
        
    Returns:
        Dictionary with rule_id and suggestion text, or None
    """
    # Get best matching rule
    selected_rule = select_best_rule()
    
    if not selected_rule:
        return None
    
    # Check weight threshold
    rule_weight = float(selected_rule.get("weight", 0.5))
    if rule_weight < weight_threshold:
        return None
    
    # Extract action from rule (use first action with type "respond" or "suggest")
    actions = selected_rule.get("actions", [])
    
    suggestion_text = None
    for action in actions:
        action_type = action.get("action_type", "").lower()
        if action_type in ["respond", "suggest"]:
            suggestion_text = action.get("action_value")
            break
    
    # If no explicit action, return None (don't suggest)
    if not suggestion_text:
        return None
    
    return {
        "rule_id": selected_rule.get("id"),
        "suggestion": suggestion_text,
        "weight": rule_weight
    }


def integrate_rule_suggestion(
    base_response: str,
    weight_threshold: float = 0.3,
    separator: str = ". "
) -> Tuple[str, Optional[int]]:
    """
    Integrate rule suggestion into response if available
    
    Args:
        base_response: Base response text
        weight_threshold: Minimum rule weight to suggest
        separator: Text separator between base and suggestion (default: ". ")
        
    Returns:
        Tuple of (final_response, rule_id) or (base_response, None)
        - final_response: Response with suggestion appended if available
        - rule_id: ID of the rule that was suggested, or None
    """
    suggestion_data = get_rule_suggestion(weight_threshold)
    
    if not suggestion_data:
        return base_response, None
    
    suggestion = suggestion_data["suggestion"]
    rule_id = suggestion_data["rule_id"]
    
    # Combine response (subtle, human-like)
    final_response = f"{base_response}{separator}{suggestion}"
    
    return final_response, rule_id

