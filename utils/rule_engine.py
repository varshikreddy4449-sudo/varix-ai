"""
VARIX Rule-Based Adaptation Engine
Explainable, rule-driven learning without ML
Adapts to user lifestyle through pattern observation and rule weights
"""

import json
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Any
from dataclasses import dataclass, asdict
from utils.memory_db import get_memory_db
from utils.context_engine import get_context_engine
from utils.memory_gateways import fetch_events_by_date


@dataclass
class Rule:
    """
    Rule structure for adaptive behavior
    """
    id: Optional[int]
    name: str
    conditions: Dict[str, Any]  # {type: value/range, e.g., "sleep": {"max": 6.5}, "event_count": {"type": "gym", "min": 2}}
    action_template: str  # Response template
    weight: float  # 0.0 - 1.0
    priority: str  # "low", "medium", "high"
    is_permanent: bool  # True = persisted, False = temporary
    created_at: str
    last_used_at: Optional[str]
    usage_count: int
    
    def to_dict(self) -> Dict:
        """Convert rule to dictionary for storage"""
        return {
            "id": self.id,
            "name": self.name,
            "conditions": json.dumps(self.conditions),
            "action_template": self.action_template,
            "weight": self.weight,
            "priority": self.priority,
            "is_permanent": 1 if self.is_permanent else 0,
            "created_at": self.created_at,
            "last_used_at": self.last_used_at,
            "usage_count": self.usage_count
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Rule':
        """Create rule from dictionary"""
        return cls(
            id=data["id"],
            name=data["name"],
            conditions=json.loads(data["conditions"]) if isinstance(data["conditions"], str) else data["conditions"],
            action_template=data["action_template"],
            weight=data["weight"],
            priority=data["priority"],
            is_permanent=bool(data.get("is_permanent", 0)),
            created_at=data["created_at"],
            last_used_at=data.get("last_used_at"),
            usage_count=data.get("usage_count", 0)
        )


class RuleEngine:
    """
    Rule-based adaptation engine
    Observes patterns, creates rules, adjusts weights, changes responses
    """
    
    PRIORITY_VALUES = {"low": 1, "medium": 2, "high": 3}
    WEIGHT_INCREASE = 0.1  # Increase weight when accepted
    WEIGHT_DECREASE = 0.15  # Decrease weight when rejected
    WEIGHT_DECAY = 0.02  # Decay per day of non-use (after 7 days)
    MIN_WEIGHT = 0.0
    MAX_WEIGHT = 1.0
    
    def __init__(self):
        self.memory_db = get_memory_db()
        self.context_engine = get_context_engine()
        self.pending_rule: Optional[Rule] = None  # Rule waiting for user confirmation
    
    def evaluate_condition(self, condition: Dict[str, Any], context: Dict) -> bool:
        """
        Evaluate a single condition against context
        
        Args:
            condition: Condition dict (e.g., {"sleep": {"max": 6.5}})
            context: Current context dict
            
        Returns:
            True if condition matches
        """
        for condition_type, condition_spec in condition.items():
            if condition_type == "sleep":
                # Check sleep condition (e.g., {"max": 6.5} or {"min": 7.0})
                recent_sleep = context.get("recent_sleep")
                if recent_sleep is None:
                    return False
                if "max" in condition_spec:
                    if recent_sleep > condition_spec["max"]:
                        return False
                if "min" in condition_spec:
                    if recent_sleep < condition_spec["min"]:
                        return False
            
            elif condition_type == "event_count":
                # Check event count (e.g., {"type": "gym", "min": 2, "days": 3})
                event_type = condition_spec.get("type")
                min_count = condition_spec.get("min", 0)
                days = condition_spec.get("days", 7)
                
                events = context.get("events", [])
                matching_events = [e for e in events if e.get("event_type") == event_type]
                if len(matching_events) < min_count:
                    return False
            
            elif condition_type == "activity":
                # Check activity level (e.g., {"intensity": "high", "min_count": 1})
                activities = context.get("activities", [])
                intensity = condition_spec.get("intensity")
                min_count = condition_spec.get("min_count", 0)
                
                matching = [a for a in activities if a.get("metadata", {}).get("intensity") == intensity]
                if len(matching) < min_count:
                    return False
            
            elif condition_type == "stress":
                # Check stress level (e.g., {"min_count": 2, "days": 7})
                stress_signals = context.get("stress_signals", [])
                min_count = condition_spec.get("min_count", 0)
                if len(stress_signals) < min_count:
                    return False
            
            elif condition_type == "time":
                # Check time of day (e.g., {"period": "morning"} or {"hour": {"min": 22}})
                hour = datetime.now().hour
                if "period" in condition_spec:
                    period_map = {"morning": (5, 12), "afternoon": (12, 17), "evening": (17, 22), "night": (22, 5)}
                    target_period = condition_spec["period"]
                    if target_period in period_map:
                        start, end = period_map[target_period]
                        if start < end:
                            if not (start <= hour < end):
                                return False
                        else:  # Night wraps around
                            if not (hour >= start or hour < end):
                                return False
                if "hour" in condition_spec:
                    hour_spec = condition_spec["hour"]
                    if "min" in hour_spec and hour < hour_spec["min"]:
                        return False
                    if "max" in hour_spec and hour >= hour_spec["max"]:
                        return False
        
        return True
    
    def get_current_context(self, days: int = 7) -> Dict:
        """
        Get current context for rule evaluation
        
        Args:
            days: Number of days to look back
            
        Returns:
            Context dictionary
        """
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        # Get recent sleep
        recent_sleep = self.context_engine.get_recent_sleep(days)
        
        # Get recent events
        events = fetch_events_by_date(start_date=start_date)
        
        # Get recent activities
        activities = self.context_engine.get_recent_activity(days)
        
        # Get recent stress
        stress_signals = self.context_engine.get_recent_stress(days)
        
        return {
            "recent_sleep": recent_sleep,
            "events": events,
            "activities": activities,
            "stress_signals": stress_signals
        }
    
    def evaluate_rule(self, rule: Rule, context: Dict) -> bool:
        """
        Evaluate if a rule's conditions match current context
        
        Args:
            rule: Rule to evaluate
            context: Current context
            
        Returns:
            True if rule matches
        """
        return self.evaluate_condition(rule.conditions, context)
    
    def get_matching_rules(self, context: Optional[Dict] = None) -> List[Rule]:
        """
        Get all rules that match current context
        
        Args:
            context: Current context (if None, fetches automatically)
            
        Returns:
            List of matching rules
        """
        if context is None:
            context = self.get_current_context()
        
        all_rules = self.get_all_rules()
        matching = []
        
        for rule in all_rules:
            if self.evaluate_rule(rule, context):
                matching.append(rule)
        
        return matching
    
    def select_rule(self, context: Optional[Dict] = None) -> Optional[Rule]:
        """
        Select ONE rule from matching rules based on priority, weight, recency
        
        Args:
            context: Current context (if None, fetches automatically)
            
        Returns:
            Selected rule or None
        """
        matching = self.get_matching_rules(context)
        
        if not matching:
            return None
        
        # Rank by: priority (highest first), weight (highest first), recency (most recent first)
        def rank_rule(rule: Rule) -> tuple:
            priority_score = self.PRIORITY_VALUES.get(rule.priority, 1)
            
            # Recency score: more recent = higher score
            if rule.last_used_at:
                try:
                    last_used = datetime.fromisoformat(rule.last_used_at)
                    days_since = (datetime.now() - last_used).days
                    recency_score = 1.0 / (1.0 + days_since)  # Decay over time
                except:
                    recency_score = 0.5
            else:
                recency_score = 1.0  # Never used = highest recency score
            
            # Combined score: priority > weight > recency
            return (
                -priority_score,  # Negative for descending sort
                -rule.weight,
                -recency_score
            )
        
        matching.sort(key=rank_rule)
        return matching[0]
    
    def generate_response(self, user_input: str, mode: str = "general") -> Optional[str]:
        """
        Generate adaptive response based on rules
        
        Args:
            user_input: User's input
            mode: Current mode
            
        Returns:
            Adaptive suggestion/response or None
        """
        context = self.get_current_context()
        rule = self.select_rule(context)
        
        if not rule:
            return None
        
        # Check if rule weight is too low (user rejected it too many times)
        if rule.weight < 0.2:
            return None
        
        # Update rule usage
        self.update_rule_usage(rule.id)
        
        # Return action template (can be enhanced with context substitution)
        return rule.action_template
    
    def update_rule_usage(self, rule_id: int):
        """Update rule's last_used_at and usage_count"""
        conn = self.memory_db._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now().isoformat()
        cursor.execute("""
            UPDATE adaptation_rules 
            SET last_used_at = ?, usage_count = usage_count + 1
            WHERE id = ?
        """, (now, rule_id))
        
        conn.commit()
        conn.close()
    
    def adapt_rule_weight(self, rule_id: int, accepted: bool):
        """
        Adapt rule weight based on user acceptance/rejection
        
        Args:
            rule_id: Rule ID
            accepted: True if user accepted, False if rejected/ignored
        """
        rule = self.get_rule_by_id(rule_id)
        if not rule:
            return
        
        if accepted:
            # Increase weight
            new_weight = min(rule.weight + self.WEIGHT_INCREASE, self.MAX_WEIGHT)
        else:
            # Decrease weight
            new_weight = max(rule.weight - self.WEIGHT_DECREASE, self.MIN_WEIGHT)
        
        conn = self.memory_db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE adaptation_rules 
            SET weight = ?
            WHERE id = ?
        """, (new_weight, rule_id))
        
        conn.commit()
        conn.close()
    
    def decay_unused_rules(self, days_threshold: int = 7):
        """
        Decay weights of unused rules
        
        Args:
            days_threshold: Only decay rules unused for this many days
        """
        threshold_date = (datetime.now() - timedelta(days=days_threshold)).isoformat()
        
        conn = self.memory_db._get_connection()
        cursor = conn.cursor()
        
        # Get rules that haven't been used recently
        cursor.execute("""
            SELECT id, weight, last_used_at 
            FROM adaptation_rules 
            WHERE (last_used_at IS NULL OR last_used_at < ?) 
            AND weight > ?
        """, (threshold_date, self.MIN_WEIGHT))
        
        rules_to_decay = cursor.fetchall()
        
        for row in rules_to_decay:
            rule_id = row["id"]
            current_weight = row["weight"]
            
            # Apply decay
            new_weight = max(current_weight - self.WEIGHT_DECAY, self.MIN_WEIGHT)
            
            cursor.execute("""
                UPDATE adaptation_rules 
                SET weight = ?
                WHERE id = ?
            """, (new_weight, rule_id))
        
        conn.commit()
        conn.close()
    
    def create_rule(
        self,
        name: str,
        conditions: Dict[str, Any],
        action_template: str,
        priority: str = "medium",
        is_permanent: bool = False
    ) -> Rule:
        """
        Create a new rule (but don't persist until user confirms)
        
        Args:
            name: Rule name
            conditions: Condition dictionary
            action_template: Response template
            priority: Priority level
            is_permanent: Whether to persist
            
        Returns:
            Created rule (pending confirmation if not permanent)
        """
        rule = Rule(
            id=None,
            name=name,
            conditions=conditions,
            action_template=action_template,
            weight=0.5,  # Start at medium weight
            priority=priority,
            is_permanent=is_permanent,
            created_at=datetime.now().isoformat(),
            last_used_at=None,
            usage_count=0
        )
        
        if is_permanent:
            return self.save_rule(rule)
        else:
            self.pending_rule = rule
            return rule
    
    def save_rule(self, rule: Rule) -> Rule:
        """
        Persist rule to database
        
        Args:
            rule: Rule to save
            
        Returns:
            Saved rule with ID
        """
        conn = self.memory_db._get_connection()
        cursor = conn.cursor()
        
        rule_dict = rule.to_dict()
        
        if rule.id:
            # Update existing
            cursor.execute("""
                UPDATE adaptation_rules 
                SET name = ?, conditions = ?, action_template = ?, 
                    weight = ?, priority = ?, is_permanent = ?, 
                    last_used_at = ?, usage_count = ?
                WHERE id = ?
            """, (
                rule_dict["name"],
                rule_dict["conditions"],
                rule_dict["action_template"],
                rule_dict["weight"],
                rule_dict["priority"],
                rule_dict["is_permanent"],
                rule_dict["last_used_at"],
                rule_dict["usage_count"],
                rule.id
            ))
        else:
            # Insert new
            cursor.execute("""
                INSERT INTO adaptation_rules 
                (name, conditions, action_template, weight, priority, is_permanent, created_at, last_used_at, usage_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                rule_dict["name"],
                rule_dict["conditions"],
                rule_dict["action_template"],
                rule_dict["weight"],
                rule_dict["priority"],
                rule_dict["is_permanent"],
                rule_dict["created_at"],
                rule_dict["last_used_at"],
                rule_dict["usage_count"]
            ))
            rule.id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        return rule
    
    def get_all_rules(self, include_temporary: bool = False) -> List[Rule]:
        """Get all rules from database"""
        conn = self.memory_db._get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM adaptation_rules WHERE 1=1"
        if not include_temporary:
            query += " AND is_permanent = 1"
        query += " ORDER BY priority DESC, weight DESC"
        
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        
        rules = []
        for row in rows:
            rules.append(Rule.from_dict(dict(row)))
        
        return rules
    
    def get_rule_by_id(self, rule_id: int) -> Optional[Rule]:
        """Get rule by ID"""
        conn = self.memory_db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM adaptation_rules WHERE id = ?", (rule_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return Rule.from_dict(dict(row))
        return None
    
    def delete_rule(self, rule_id: int) -> bool:
        """
        Delete a rule
        
        Args:
            rule_id: Rule ID to delete
            
        Returns:
            True if deleted
        """
        conn = self.memory_db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM adaptation_rules WHERE id = ?", (rule_id,))
        deleted = cursor.rowcount > 0
        
        conn.commit()
        conn.close()
        
        return deleted
    
    def find_rules_by_pattern(self, pattern_name: str) -> List[Rule]:
        """
        Find rules by name pattern (for forget commands)
        
        Args:
            pattern_name: Pattern to search for
            
        Returns:
            List of matching rules
        """
        all_rules = self.get_all_rules()
        pattern_lower = pattern_name.lower()
        
        matching = []
        for rule in all_rules:
            if pattern_lower in rule.name.lower():
                matching.append(rule)
        
        return matching
    
    def should_ask_for_confirmation(self, rule: Rule) -> bool:
        """Check if we should ask user before persisting rule"""
        return not rule.is_permanent
    
    def handle_forget_command(self, text: str) -> Optional[str]:
        """
        Handle forget/delete rule commands
        
        Args:
            text: User input
            
        Returns:
            Confirmation message or None
        """
        text_lower = text.lower()
        
        if "forget" not in text_lower and "delete" not in text_lower and "remove" not in text_lower:
            return None
        
        # Extract pattern from text (simple heuristic)
        # "forget the rest rule" -> "rest"
        # "forget that rule" -> try to match recent rule
        
        # Clear pending rule if exists
        if self.pending_rule:
            if "that" in text_lower or "this" in text_lower or "pattern" in text_lower:
                self.pending_rule = None
                return "Got it. I won't remember that pattern."
        
        # Try to find and delete matching rules
        # Simple: look for rule names in text
        all_rules = self.get_all_rules()
        matching_rules = []
        
        for rule in all_rules:
            rule_name_words = rule.name.lower().replace("_", " ").split()
            if any(word in text_lower for word in rule_name_words):
                matching_rules.append(rule)
        
        # If exactly one match, delete it
        if len(matching_rules) == 1:
            rule = matching_rules[0]
            if self.delete_rule(rule.id):
                return f"Got it. I've forgotten the '{rule.name}' pattern."
        
        # If multiple matches or no matches, acknowledge
        if matching_rules:
            return "Which specific pattern would you like me to forget?"
        
        return "I don't have that pattern stored. Which rule would you like me to forget?"
    
    def handle_remember_pattern_command(self, text: str) -> Optional[str]:
        """
        Handle "remember this pattern" commands
        
        Args:
            text: User input
            
        Returns:
            Confirmation message or None
        """
        text_lower = text.lower()
        
        if "remember" not in text_lower or "pattern" not in text_lower:
            return None
        
        # If there's a pending rule, save it
        if self.pending_rule:
            self.pending_rule.is_permanent = True
            saved_rule = self.save_rule(self.pending_rule)
            self.pending_rule = None
            return f"I'll remember this pattern: '{saved_rule.name}'."
        
        return None
    
    def ask_pattern_confirmation(self, rule: Rule) -> str:
        """
        Ask user if they want to remember a pattern
        
        Args:
            rule: Rule to confirm
            
        Returns:
            Question string
        """
        return f"Do you want me to remember this pattern?"


    def initialize_default_rules(self):
        """Initialize default rules if they don't exist"""
        existing_rules = self.get_all_rules()
        if existing_rules:
            return  # Already initialized
        
        default_rules = [
            Rule(
                id=None,
                name="rest_after_leg_workouts",
                conditions={
                    "event_count": {"type": "gym", "min": 2, "days": 3},
                    "sleep": {"max": 6.5}
                },
                action_template="You've been training hard and sleeping less. Consider taking a rest day for better recovery.",
                weight=0.6,
                priority="high",
                is_permanent=True,
                created_at=datetime.now().isoformat(),
                last_used_at=None,
                usage_count=0
            ),
            Rule(
                id=None,
                name="low_sleep_warning",
                conditions={
                    "sleep": {"max": 5.5}
                },
                action_template="You've been getting less sleep. Rest is crucial for recovery and performance.",
                weight=0.7,
                priority="medium",
                is_permanent=True,
                created_at=datetime.now().isoformat(),
                last_used_at=None,
                usage_count=0
            ),
            Rule(
                id=None,
                name="high_stress_suggestion",
                conditions={
                    "stress": {"min_count": 3, "days": 7}
                },
                action_template="You've been under a lot of pressure. Maybe take a break or do something relaxing.",
                weight=0.5,
                priority="medium",
                is_permanent=True,
                created_at=datetime.now().isoformat(),
                last_used_at=None,
                usage_count=0
            ),
        ]
        
        for rule in default_rules:
            self.save_rule(rule)


# Global instance
_rule_engine = None

def get_rule_engine() -> RuleEngine:
    """Get global RuleEngine instance"""
    global _rule_engine
    if _rule_engine is None:
        _rule_engine = RuleEngine()
        _rule_engine.initialize_default_rules()
    return _rule_engine

