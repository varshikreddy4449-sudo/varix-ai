"""
VARIX Journal Mode Handler
Empathetic friend mode for emotional support and journaling
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.rule_response import integrate_rule_suggestion
from utils.rule_feedback import capture_rule_feedback, detect_feedback_from_input
from utils.ollama_phrasing import phrase_response

class JournalMode:
    """
    Journal/Emotional Support Mode
    Acts like a supportive friend: empathetic, non-judgmental, no unsolicited advice
    """
    
    def __init__(self):
        self.last_suggestion_rule_id = None  # Track last suggested rule for feedback
    
    def process(self, user_input: str) -> str:
        """
        Process emotional/journal queries with empathy
        
        Args:
            user_input: User's emotional expression
            
        Returns:
            Warm, empathetic response
        """
        text_lower = user_input.lower()
        
        # Handle rule feedback (accept/reject/ignore)
        if self.last_suggestion_rule_id:
            feedback_type = detect_feedback_from_input(user_input)
            if feedback_type:
                # Explicit feedback: accept or reject
                capture_rule_feedback(self.last_suggestion_rule_id, feedback_type)
            else:
                # No explicit feedback detected: mark as ignored
                capture_rule_feedback(self.last_suggestion_rule_id, "ignored")
            # Clear suggestion tracking after processing feedback
            self.last_suggestion_rule_id = None
        
        # Detect emotional tone
        mood = self._detect_mood(text_lower)
        
        # Generate appropriate response
        base_response = self._generate_empathetic_response(user_input, mood)
        
        # Subtly add rule suggestion if available (optional, doesn't override intent)
        if self.last_suggestion_rule_id is None:
            final_response, rule_id = integrate_rule_suggestion(base_response, weight_threshold=0.3)
            if rule_id:
                self.last_suggestion_rule_id = rule_id
            # Ollama phrasing: natural language (HOW to say it)
            final_response = phrase_response(final_response, user_input, "journal")
            return final_response
        # Ollama phrasing even without rule suggestion
        base_response = phrase_response(base_response, user_input, "journal")
        return base_response
    
    def _detect_mood(self, text: str) -> str:
        """
        Detect emotional state from text
        
        Args:
            text: User input (lowercase)
            
        Returns:
            Mood label: sad, anxious, angry, stressed, neutral
        """
        # Sad/depressed
        if any(word in text for word in ["sad", "depressed", "lonely", "down", "crying", "feeling low"]):
            return "sad"
        
        # Anxious/worried
        if any(word in text for word in ["anxious", "worried", "scared", "afraid", "nervous"]):
            return "anxious"
        
        # Angry/frustrated
        if any(word in text for word in ["angry", "frustrated", "upset", "mad", "hate"]):
            return "angry"
        
        # Stressed
        if any(word in text for word in ["stressed", "overwhelmed", "pressure", "burnt out"]):
            return "stressed"
        
        return "neutral"
    
    def _generate_empathetic_response(self, user_input: str, mood: str) -> str:
        """
        Generate empathetic response based on mood
        
        Args:
            user_input: User's message
            mood: Detected mood
            
        Returns:
            Empathetic response
        """
        responses = {
            "sad": "I hear you. It sounds like you're going through a difficult time. That's okay - it's normal to feel this way sometimes. Want to talk more about it?",
            
            "anxious": "That sounds stressful. Anxiety can be overwhelming. Remember to breathe deeply. You're not alone in this. I'm here to listen.",
            
            "angry": "I can sense your frustration. It's valid to feel angry about things. Taking a moment to calm down might help. What's bothering you?",
            
            "stressed": "You sound overwhelmed. That's a sign you might need to slow down and take care of yourself. What would help you feel better right now?",
            
            "neutral": "I'm listening. Tell me more about what's on your mind. I'm here for you, judgment-free."
        }
        
        base_response = responses.get(mood, responses["neutral"])
        return base_response
