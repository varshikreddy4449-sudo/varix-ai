"""
VARIX Intelligence Core
Intent-Ahead Assistance, Decision Simulator, Trust-Based Memory
"""

from typing import Dict, Optional, List
from datetime import datetime
from utils.context_engine import get_context_engine
from utils.assistant_memory import get_memory

class IntentAheadAssistant:
    """
    Proactively suggests next logical action based on user intent
    Tracks last actions and suggests naturally
    """
    
    def __init__(self):
        self.memory = get_memory()
        self.context = get_context_engine()
        self.last_action = None
        self.suggestion_cooldown = {}  # Track when last suggestion was made
    
    def track_action(self, action: str):
        """Track an action that was just performed"""
        self.last_action = action
    
    def get_suggestion(self, last_action: Optional[str] = None) -> Optional[str]:
        """
        Generate proactive suggestion based on last action
        
        Args:
            last_action: What VARIX just did (if None, uses tracked last_action)
            
        Returns:
            Suggestion string or None
        """
        action = last_action or self.last_action
        
        if not action:
            return None
        
        # Check cooldown (don't suggest same thing repeatedly)
        from datetime import datetime
        now = datetime.now()
        if action in self.suggestion_cooldown:
            last_suggested = self.suggestion_cooldown[action]
            if (now - last_suggested).total_seconds() < 300:  # 5 minute cooldown
                return None
        
        # Generate suggestion based on action
        suggestion = self._generate_suggestion(action)
        
        if suggestion:
            self.suggestion_cooldown[action] = now
        
        return suggestion
    
    def _generate_suggestion(self, action: str) -> Optional[str]:
        """
        Generate natural suggestion for an action
        
        Args:
            action: Action identifier
            
        Returns:
            Natural suggestion or None
        """
        suggestions = {
            "directions_opened": "Want traffic updates?",
            "workout_detected": "Should I log this session?",
            "appointment_saved": "Want me to remind you?",
            "place_found": "Need directions or distance?",
            "task_created": "Set a due date?",
            "reminder_created": "Want me to check it later?",
            "event_logged": "Anything else to add?",
        }
        
        return suggestions.get(action)
    
    def should_suggest(self, action: str) -> bool:
        """
        Determine if suggestion should be made (avoid overwhelming)
        
        Args:
            action: Action identifier
            
        Returns:
            True if should suggest
        """
        # Only suggest for certain actions
        suggestable_actions = [
            "directions_opened",
            "workout_detected",
            "appointment_saved",
            "reminder_created"
        ]
        return action in suggestable_actions

class DecisionSimulator:
    """
    Helps simulate decisions by presenting trade-offs
    Does NOT force decisions, encourages user autonomy
    """
    
    def simulate_decision(self, decision_text: str) -> Optional[str]:
        """
        Analyze decision and present trade-offs
        
        Args:
            decision_text: User's decision question (e.g., "Should I go to gym or rest?")
            
        Returns:
            Trade-off analysis or None
        """
        text_lower = decision_text.lower()
        
        # Gym vs Rest decision
        if "gym" in text_lower and ("rest" in text_lower or "skip" in text_lower):
            context = get_context_engine()
            recent_activity = context.get_recent_activity(2)
            
            if recent_activity:
                return "If you train today, recovery may drop for tomorrow's legs. If you rest, performance improves. What matters more today?"
            else:
                return "You haven't trained recently. Training today builds momentum. Resting maintains freshness. What's your priority?"
        
        # Work vs Break decision
        if "work" in text_lower and ("break" in text_lower or "rest" in text_lower):
            return "Working now advances progress but may drain focus later. Taking a break refreshes you but delays completion. What feels right?"
        
        # Study vs Relax decision
        if "study" in text_lower and ("relax" in text_lower or "rest" in text_lower):
            return "Studying now solidifies learning but may cause fatigue. Relaxing recharges you but pushes study time later. What's your energy level?"
        
        return None

class TrustBasedMemory:
    """
    Respects memory boundaries, asks before remembering
    Supports temporary, permanent, and private notes
    """
    
    def __init__(self):
        self.memory = get_memory()
        self.pending_memory = None
    
    def should_remember(self, text: str) -> bool:
        """
        Determine if VARIX should ask before remembering
        
        Args:
            text: User input
            
        Returns:
            True if should ask, False if explicit command
        """
        text_lower = text.lower()
        
        # Explicit memory commands don't need asking
        explicit_commands = [
            "remember this", "save this", "store this",
            "don't remember", "forget that", "delete that"
        ]
        
        if any(cmd in text_lower for cmd in explicit_commands):
            return False
        
        # Personal information should ask
        personal_indicators = [
            "my", "i have", "i am", "i feel", "i went",
            "appointment", "meeting", "schedule"
        ]
        
        return any(indicator in text_lower for indicator in personal_indicators)
    
    def handle_forget_command(self, text: str) -> Optional[str]:
        """
        Handle forget/delete commands
        
        Args:
            text: User input
            
        Returns:
            Confirmation message or None
        """
        text_lower = text.lower()
        
        if "forget" in text_lower or "delete" in text_lower or "remove" in text_lower:
            # Simple implementation: acknowledge
            # Full implementation would identify what to forget
            return "Got it. I won't remember that."
        
        return None
    
    def ask_memory_permission(self, content: str) -> str:
        """
        Ask user if they want to remember something
        
        Args:
            content: What VARIX wants to remember
            
        Returns:
            Question string
        """
        return f"Do you want me to remember this?"

# Global instances
_intent_ahead = None
_decision_sim = None
_trust_memory = None

def get_intent_ahead() -> IntentAheadAssistant:
    """Get global IntentAheadAssistant instance"""
    global _intent_ahead
    if _intent_ahead is None:
        _intent_ahead = IntentAheadAssistant()
    return _intent_ahead

def get_decision_simulator() -> DecisionSimulator:
    """Get global DecisionSimulator instance"""
    global _decision_sim
    if _decision_sim is None:
        _decision_sim = DecisionSimulator()
    return _decision_sim

def get_trust_memory() -> TrustBasedMemory:
    """Get global TrustBasedMemory instance"""
    global _trust_memory
    if _trust_memory is None:
        _trust_memory = TrustBasedMemory()
    return _trust_memory

