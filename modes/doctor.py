"""
VARIX Doctor Mode Handler
Handles: Fever, headache, pain, cough, cold, nausea, medical queries
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.rule_response import integrate_rule_suggestion
from utils.rule_feedback import capture_rule_feedback, detect_feedback_from_input
from utils.ollama_phrasing import phrase_response
from utils.safety_filters import get_safety_filter

class DoctorMode:
    """
    Doctor/Medical Assistant Mode
    Safe, non-diagnostic guidance for health-related queries
    """
    
    def __init__(self):
        self.last_suggestion_rule_id = None  # Track last suggested rule for feedback
        self.safety_filter = get_safety_filter()
    
    def process(self, user_input: str) -> str:
        """
        Process medical/health queries safely
        
        Args:
            user_input: User's health query
            
        Returns:
            Safe, non-diagnostic guidance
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
        
        # Common symptoms
        responses = {
            "fever": "Fever can indicate an infection. Rest, drink fluids, and monitor your temperature. If it persists beyond 3 days or exceeds 103°F, consult a doctor.",
            
            "headache": "For headaches, try resting, staying hydrated, and taking over-the-counter pain relievers if needed. If severe or persistent, see a doctor.",
            
            "cough": "Coughs can be viral or bacterial. Drink warm liquids, use honey, and rest. If it worsens or lasts over a week, consult a doctor.",
            
            "cold": "For a cold, get rest, stay hydrated, and use saline drops or steam inhalation. Most colds improve in 7-10 days.",
            
            "nausea": "Nausea can have many causes. Try sipping ginger tea, eat small portions, and rest. If accompanied by fever, seek medical advice.",
            
            "pain": "For pain, rest the affected area, apply ice or heat, and take over-the-counter pain relief. See a doctor if it's severe or persistent.",
            
            "blood pressure": "Monitor your blood pressure regularly. Maintain a healthy diet, exercise, and reduce salt intake. Consult a doctor for medication if needed.",
            
            "sugar": "Manage blood sugar with a balanced diet, exercise, and stress management. If diabetic, follow your doctor's treatment plan.",
        }
        
        # Check for symptom keywords
        for symptom, response in responses.items():
            if symptom in text_lower:
                base_response = self._safe_response(response)
                # Apply safety filter
                base_response, is_safe = self.safety_filter.validate_medical_response(base_response, user_input)
                if not is_safe:
                    return base_response  # Return blocked response
                # Subtly add rule suggestion if available (optional, doesn't override intent)
                if self.last_suggestion_rule_id is None:
                    final_response, rule_id = integrate_rule_suggestion(base_response, weight_threshold=0.3)
                    if rule_id:
                        self.last_suggestion_rule_id = rule_id
                    # Ollama phrasing: natural language (HOW to say it)
                    final_response = phrase_response(final_response, user_input, "doctor")
                    return final_response
                # Ollama phrasing even without rule suggestion
                base_response = phrase_response(base_response, user_input, "doctor")
                return base_response
        
        # Default medical response with optional rule suggestion
        base_response = self._safe_response("Describe your symptoms, and I'll provide general guidance. Remember, I'm not a substitute for professional medical advice.")
        # Apply safety filter
        base_response, is_safe = self.safety_filter.validate_medical_response(base_response, user_input)
        if not is_safe:
            return base_response  # Return blocked response
        if self.last_suggestion_rule_id is None:
            final_response, rule_id = integrate_rule_suggestion(base_response, weight_threshold=0.3)
            if rule_id:
                self.last_suggestion_rule_id = rule_id
            # Ollama phrasing: natural language (HOW to say it)
            final_response = phrase_response(final_response, user_input, "doctor")
            return final_response
        # Ollama phrasing even without rule suggestion
        base_response = phrase_response(base_response, user_input, "doctor")
        return base_response
    
    def _safe_response(self, response: str) -> str:
        """
        Wrap medical response with necessary disclaimers
        
        Args:
            response: Medical guidance
            
        Returns:
            Response with disclaimer
        """
        disclaimer = "Remember: This is general information only, not a medical diagnosis or prescription. Always consult a qualified doctor for serious health concerns."
        return f"{response}\n\n⚠️  {disclaimer}"

