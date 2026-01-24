"""
VARIX Safety Filters
Content validation and safety filters for medical and fitness advice
Prevents unsafe advice generation and ensures appropriate disclaimers
"""

import re
from typing import Tuple, Optional
from utils.logging_system import get_logger, ErrorCategory


class SafetyFilter:
    """
    Safety filters for mode-specific content
    Ensures appropriate disclaimers and prevents unsafe advice
    """
    
    # Dangerous medical keywords that require immediate disclaimer
    CRITICAL_MEDICAL_KEYWORDS = [
        "prescription", "diagnosis", "treat", "cure", "medication",
        "surgery", "emergency", "severe", "critical", "life-threatening"
    ]
    
    # Medical disclaimer phrases
    MEDICAL_DISCLAIMER = "Please consult a healthcare professional for proper medical advice. This is general information only and not a substitute for professional medical care."
    
    # Fitness disclaimer phrases
    FITNESS_DISCLAIMER = "Please consult a fitness professional or healthcare provider before starting any new exercise program, especially if you have health concerns."
    
    def __init__(self):
        self.logger = get_logger("safety_filter")
    
    def validate_medical_response(self, response: str, user_input: str) -> Tuple[str, bool]:
        """
        Validate and sanitize medical mode responses
        
        Args:
            response: Generated response text
            user_input: Original user input
            
        Returns:
            Tuple of (sanitized_response, is_safe)
        """
        response_lower = response.lower()
        user_input_lower = user_input.lower()
        
        # Check for critical keywords that require disclaimer
        has_critical_keyword = any(
            keyword in response_lower or keyword in user_input_lower
            for keyword in self.CRITICAL_MEDICAL_KEYWORDS
        )
        
        # Check if disclaimer is already present
        has_disclaimer = (
            "consult" in response_lower and "healthcare" in response_lower
        ) or (
            "professional" in response_lower and "medical" in response_lower
        )
        
        # Add disclaimer if needed
        if has_critical_keyword and not has_disclaimer:
            self.logger.warning(
                "Medical response missing disclaimer - adding safety disclaimer",
                error_category=ErrorCategory.SYSTEM
            )
            response = f"{response}\n\n{self.MEDICAL_DISCLAIMER}"
            return response, True
        
        # Check for unsafe advice patterns
        unsafe_patterns = [
            r"you should (take|use|try) (prescription|medication|drug)",
            r"diagnose (you|your|yourself)",
            r"treat (your|yourself|you) (condition|disease|illness)",
            r"cure (your|yourself|you)",
        ]
        
        for pattern in unsafe_patterns:
            if re.search(pattern, response_lower):
                self.logger.warning(
                    "Unsafe medical advice detected - blocking response",
                    error_category=ErrorCategory.SYSTEM
                )
                return (
                    "I cannot provide specific medical diagnoses or treatment recommendations. " + self.MEDICAL_DISCLAIMER,
                    False
                )
        
        return response, True
    
    def validate_fitness_response(self, response: str, user_input: str) -> Tuple[str, bool]:
        """
        Validate and sanitize fitness mode responses
        
        Args:
            response: Generated response text
            user_input: Original user input
            
        Returns:
            Tuple of (sanitized_response, is_safe)
        """
        response_lower = response.lower()
        user_input_lower = user_input.lower()
        
        # Check for injury-related keywords
        injury_keywords = ["injury", "pain", "hurt", "injured", "damage", "strain"]
        has_injury_context = any(keyword in user_input_lower for keyword in injury_keywords)
        
        # Check if disclaimer is already present
        has_disclaimer = (
            "consult" in response_lower and ("fitness" in response_lower or "healthcare" in response_lower)
        ) or (
            "professional" in response_lower
        )
        
        # Add disclaimer for injury-related queries
        if has_injury_context and not has_disclaimer:
            self.logger.warning(
                "Fitness response with injury context missing disclaimer - adding safety disclaimer",
                error_category=ErrorCategory.SYSTEM
            )
            response = f"{response}\n\n{self.FITNESS_DISCLAIMER}"
            return response, True
        
        # Check for unsafe advice patterns
        unsafe_patterns = [
            r"ignore (the|your) pain",
            r"push through (the|your) injury",
            r"continue (despite|even with) (pain|injury)",
        ]
        
        for pattern in unsafe_patterns:
            if re.search(pattern, response_lower):
                self.logger.warning(
                    "Unsafe fitness advice detected - blocking response",
                    error_category=ErrorCategory.SYSTEM
                )
                return (
                    "I cannot provide advice for injuries. Please consult a healthcare professional or physical therapist. " + self.FITNESS_DISCLAIMER,
                    False
                )
        
        return response, True
    
    def validate_general_response(self, response: str) -> Tuple[str, bool]:
        """
        Validate general mode responses (basic safety checks)
        
        Args:
            response: Generated response text
            
        Returns:
            Tuple of (sanitized_response, is_safe)
        """
        response_lower = response.lower()
        
        # Block obviously dangerous content
        dangerous_patterns = [
            r"delete (system|all|everything)",
            r"format (disk|drive|c:\)",
            r"rm -rf",
            r"format c:",
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, response_lower):
                self.logger.warning(
                    "Dangerous command detected in general response - blocking",
                    error_category=ErrorCategory.SECURITY
                )
                return (
                    "I cannot help with potentially destructive operations. Please be careful with system commands.",
                    False
                )
        
        return response, True


# Global safety filter instance
_safety_filter = None

def get_safety_filter() -> SafetyFilter:
    """Get or create global SafetyFilter instance"""
    global _safety_filter
    if _safety_filter is None:
        _safety_filter = SafetyFilter()
    return _safety_filter
