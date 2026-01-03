"""
VARIX Adaptation Engine
Safe, explainable, rule-based behavior adaptation system

PURPOSE:
- Observe user behavior outcomes
- Store behavioral patterns
- Suggest gentle adaptations based on patterns

THIS IS NOT AI TRAINING.
THIS IS BEHAVIOR SCORING AND PATTERN OBSERVATION.
"""

import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from config import DATA_DIR

# Adaptation thresholds
MIN_OBSERVATIONS_FOR_ADAPTATION = 3  # Need at least 3 observations before suggesting
CONFIDENCE_THRESHOLD = 0.6  # Suggest adaptation when pattern confidence >= 0.6

# Behavior types we adapt
ADAPTABLE_BEHAVIORS = [
    "reminder_timing",  # User's preferred reminder times
    "suggestion_acceptance",  # Which suggestions user accepts/ignores
]

# Behaviors we DO NOT adapt (safety)
NON_ADAPTABLE_BEHAVIORS = [
    "medical_advice",
    "emotional_responses",
    "core_personality",
]


class BehaviorRecord:
    """Single behavior observation record"""
    
    def __init__(
        self,
        event_type: str,
        context: Dict,
        outcome: str,  # "accepted", "dismissed", "ignored"
        timestamp: Optional[datetime] = None
    ):
        self.event_type = event_type  # e.g., "workout_reminder", "morning_reminder"
        self.context = context  # {"time_of_day": "06:00", "day_of_week": "Monday"}
        self.outcome = outcome  # "accepted", "dismissed", "ignored"
        self.timestamp = timestamp or datetime.now()
        self.confidence_score = 0.5  # Start neutral


class AdaptationEngine:
    """
    Lightweight adaptation engine for behavior pattern observation
    
    SAFETY RULES:
    - Never auto-changes behavior
    - Only suggests alternatives
    - Falls back gracefully on errors
    - Uses existing data sources only
    """
    
    def __init__(self, data_file: str = "adaptation_data.json"):
        """Initialize adaptation engine"""
        self.data_file = DATA_DIR / data_file
        self._file_lock = threading.Lock()
        self.behavior_records: List[Dict] = []
        self._load_data()
    
    def _load_data(self) -> None:
        """Load behavior records from JSON file"""
        with self._file_lock:
            try:
                if self.data_file.exists():
                    with open(self.data_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        self.behavior_records = data.get("records", [])
                else:
                    self.behavior_records = []
            except (json.JSONDecodeError, IOError) as e:
                # Corrupted file - start fresh (safe fallback)
                print(f"[ADAPTATION] Warning: Could not load adaptation data: {e}")
                self.behavior_records = []
    
    def _save_data(self) -> None:
        """Save behavior records to JSON file (atomic write)"""
        with self._file_lock:
            try:
                self.data_file.parent.mkdir(parents=True, exist_ok=True)
                
                # Atomic write
                temp_file = self.data_file.with_suffix('.json.tmp')
                data = {"records": self.behavior_records}
                
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False, default=str)
                
                temp_file.replace(self.data_file)
            except Exception as e:
                print(f"[ADAPTATION] Warning: Could not save adaptation data: {e}")
                # Fail silently - adaptation is optional
    
    def record_behavior(
        self,
        event_type: str,
        context: Dict,
        outcome: str
    ) -> None:
        """
        Record a behavior observation
        
        Args:
            event_type: Type of event (e.g., "workout_reminder_early")
            context: Context dict (e.g., {"time_of_day": "06:00", "day_of_week": "Monday"})
            outcome: "accepted", "dismissed", or "ignored"
        """
        if event_type in NON_ADAPTABLE_BEHAVIORS:
            return  # Safety: don't record non-adaptable behaviors
        
        try:
            record = {
                "event_type": event_type,
                "context": context,
                "outcome": outcome,
                "timestamp": datetime.now().isoformat()
            }
            
            self.behavior_records.append(record)
            
            # Keep only last 1000 records (prevent file bloat)
            if len(self.behavior_records) > 1000:
                self.behavior_records = self.behavior_records[-1000:]
            
            self._save_data()
        except Exception as e:
            print(f"[ADAPTATION] Warning: Could not record behavior: {e}")
            # Fail silently - adaptation is optional
    
    def get_pattern_confidence(
        self,
        event_type: str,
        context_filter: Optional[Dict] = None
    ) -> Tuple[float, int]:
        """
        Calculate pattern confidence for a behavior type
        
        Args:
            event_type: Type of event to analyze
            context_filter: Optional context filter (e.g., {"time_of_day": "06:00"})
        
        Returns:
            Tuple of (confidence_score, observation_count)
            - confidence_score: 0.0 to 1.0 (higher = stronger pattern)
            - observation_count: Number of observations
        """
        try:
            # Filter records by event type and context
            matching_records = [
                r for r in self.behavior_records
                if r.get("event_type") == event_type
            ]
            
            if context_filter:
                matching_records = [
                    r for r in matching_records
                    if all(r.get("context", {}).get(k) == v for k, v in context_filter.items())
                ]
            
            if len(matching_records) < MIN_OBSERVATIONS_FOR_ADAPTATION:
                return 0.5, len(matching_records)  # Not enough data
            
            # Calculate confidence based on outcome distribution
            outcomes = [r.get("outcome") for r in matching_records]
            ignored_count = outcomes.count("ignored") + outcomes.count("dismissed")
            accepted_count = outcomes.count("accepted")
            total = len(outcomes)
            
            # Higher confidence if outcomes are consistent
            if ignored_count > accepted_count:
                # Pattern: user ignores this behavior
                confidence = ignored_count / total
            elif accepted_count > ignored_count:
                # Pattern: user accepts this behavior
                confidence = accepted_count / total
            else:
                # Mixed outcomes - low confidence
                confidence = 0.5
            
            return confidence, total
        except Exception as e:
            print(f"[ADAPTATION] Warning: Could not calculate pattern: {e}")
            return 0.5, 0  # Safe fallback
    
    def suggest_adaptation(
        self,
        event_type: str,
        context: Dict
    ) -> Optional[str]:
        """
        Suggest an adaptation if pattern is strong enough
        
        IMPORTANT: This ONLY suggests - never auto-changes behavior
        
        Args:
            event_type: Type of event (e.g., "workout_reminder_early")
            context: Current context
        
        Returns:
            Suggestion message or None if no suggestion
        """
        try:
            # Check if we have enough observations
            confidence, count = self.get_pattern_confidence(event_type, context)
            
            if count < MIN_OBSERVATIONS_FOR_ADAPTATION:
                return None  # Not enough data
            
            if confidence < CONFIDENCE_THRESHOLD:
                return None  # Pattern not strong enough
            
            # Analyze pattern
            matching_records = [
                r for r in self.behavior_records
                if r.get("event_type") == event_type
                and all(r.get("context", {}).get(k) == v for k, v in context.items())
            ]
            
            outcomes = [r.get("outcome") for r in matching_records]
            ignored_count = outcomes.count("ignored") + outcomes.count("dismissed")
            
            # Suggest adaptation if user consistently ignores
            if ignored_count >= MIN_OBSERVATIONS_FOR_ADAPTATION:
                # Generate contextual suggestion
                if "workout" in event_type.lower() or "exercise" in event_type.lower():
                    if context.get("time_of_day", "").startswith(("05:", "06:", "07:")):
                        return "You usually skip early workouts. Want me to remind you in the evening instead?"
                
                if "reminder" in event_type.lower():
                    if context.get("time_of_day", "").startswith(("05:", "06:", "07:")):
                        return "You often skip early reminders. Want me to suggest a later time?"
            
            return None
        except Exception as e:
            print(f"[ADAPTATION] Warning: Could not generate suggestion: {e}")
            return None  # Safe fallback - no suggestion if error
    
    def get_reminder_timing_preference(
        self,
        reminder_type: str
    ) -> Optional[str]:
        """
        Get preferred reminder time based on past behavior
        
        Args:
            reminder_type: Type of reminder (e.g., "workout", "medication")
        
        Returns:
            Preferred time string (e.g., "18:00") or None if no preference
        """
        try:
            # Look for patterns in reminder timing
            event_pattern = f"{reminder_type}_reminder"
            
            # Analyze outcomes by time of day
            time_outcomes: Dict[str, List[str]] = {}
            
            for record in self.behavior_records:
                if event_pattern in record.get("event_type", ""):
                    time_key = record.get("context", {}).get("time_of_day", "")
                    if time_key:
                        if time_key not in time_outcomes:
                            time_outcomes[time_key] = []
                        time_outcomes[time_key].append(record.get("outcome", "ignored"))
            
            # Find time with highest acceptance rate
            best_time = None
            best_acceptance_rate = 0.0
            
            for time_key, outcomes in time_outcomes.items():
                if len(outcomes) >= MIN_OBSERVATIONS_FOR_ADAPTATION:
                    acceptance_rate = outcomes.count("accepted") / len(outcomes)
                    if acceptance_rate > best_acceptance_rate:
                        best_acceptance_rate = acceptance_rate
                        best_time = time_key
            
            # Only return preference if acceptance rate is good
            if best_acceptance_rate >= CONFIDENCE_THRESHOLD:
                return best_time
            
            return None
        except Exception as e:
            print(f"[ADAPTATION] Warning: Could not get timing preference: {e}")
            return None  # Safe fallback


# Global instance
_adaptation_engine = None
_adaptation_lock = threading.Lock()


def get_adaptation_engine() -> AdaptationEngine:
    """Get or create global adaptation engine instance"""
    global _adaptation_engine
    if _adaptation_engine is None:
        with _adaptation_lock:
            if _adaptation_engine is None:
                try:
                    _adaptation_engine = AdaptationEngine()
                except Exception as e:
                    print(f"[ADAPTATION] Warning: Could not initialize adaptation engine: {e}")
                    # Return a no-op instance that does nothing
                    _adaptation_engine = AdaptationEngine()
    return _adaptation_engine

