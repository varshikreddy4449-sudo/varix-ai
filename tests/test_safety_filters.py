"""
Unit tests for safety filters
"""

import unittest
from utils.safety_filters import SafetyFilter


class TestSafetyFilter(unittest.TestCase):
    """Test safety filter functions"""
    
    def setUp(self):
        self.filter = SafetyFilter()
    
    def test_validate_medical_response(self):
        """Test medical response validation"""
        # Response with critical keyword should get disclaimer
        response = "You should take prescription medication"
        user_input = "I have a fever"
        
        sanitized, is_safe = self.filter.validate_medical_response(response, user_input)
        self.assertTrue(is_safe)
        self.assertIn("consult", sanitized.lower())
        
        # Unsafe response should be blocked
        unsafe_response = "You should diagnose yourself with diabetes"
        sanitized, is_safe = self.filter.validate_medical_response(unsafe_response, user_input)
        self.assertFalse(is_safe)
        self.assertIn("cannot", sanitized.lower())
    
    def test_validate_fitness_response(self):
        """Test fitness response validation"""
        # Response with injury context should get disclaimer
        response = "Continue your workout routine"
        user_input = "I have a knee injury"
        
        sanitized, is_safe = self.filter.validate_fitness_response(response, user_input)
        self.assertTrue(is_safe)
        self.assertIn("consult", sanitized.lower())
        
        # Unsafe advice should be blocked
        unsafe_response = "Ignore the pain and push through"
        sanitized, is_safe = self.filter.validate_fitness_response(unsafe_response, user_input)
        self.assertFalse(is_safe)
        self.assertIn("cannot", sanitized.lower())


if __name__ == "__main__":
    unittest.main()
