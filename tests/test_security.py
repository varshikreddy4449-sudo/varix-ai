"""
Unit tests for security validation
"""

import unittest
from pathlib import Path
from utils.security import SecurityValidator, SecurityMiddleware


class TestSecurityValidator(unittest.TestCase):
    """Test security validation functions"""
    
    def setUp(self):
        self.validator = SecurityValidator()
    
    def test_sanitize_text(self):
        """Test text sanitization"""
        # Test dangerous patterns
        dangerous = "test<script>alert('xss')</script>"
        sanitized = self.validator.sanitize_text(dangerous)
        self.assertNotIn("<script>", sanitized)
        
        # Test path traversal
        traversal = "../../etc/passwd"
        sanitized = self.validator.sanitize_text(traversal)
        self.assertNotIn("../", sanitized)
    
    def test_validate_text(self):
        """Test text validation"""
        # Valid text
        is_valid, error = self.validator.validate_text("Hello world")
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Empty text
        is_valid, error = self.validator.validate_text("", allow_empty=True)
        self.assertTrue(is_valid)
        
        is_valid, error = self.validator.validate_text("", allow_empty=False)
        self.assertFalse(is_valid)
    
    def test_validate_path(self):
        """Test path validation"""
        base_dir = Path("/tmp")
        test_path = Path("/tmp/test.txt")
        
        is_valid, error, safe_path = self.validator.validate_path(test_path, base_dir)
        self.assertTrue(is_valid)
        self.assertIsNotNone(safe_path)
        
        # Path traversal attempt
        traversal_path = Path("/tmp/../../etc/passwd")
        is_valid, error, safe_path = self.validator.validate_path(traversal_path, base_dir)
        self.assertFalse(is_valid)
    
    def test_validate_file_extension(self):
        """Test file extension validation"""
        # Valid extension
        is_valid, error = self.validator.validate_file_extension("test.wav")
        self.assertTrue(is_valid)
        
        # Invalid extension
        is_valid, error = self.validator.validate_file_extension("test.exe")
        self.assertFalse(is_valid)


class TestSecurityMiddleware(unittest.TestCase):
    """Test security middleware"""
    
    def test_validate_request_data(self):
        """Test request data validation"""
        middleware = SecurityMiddleware()
        
        # Valid data
        data = {"text": "Hello world"}
        is_valid, error, sanitized = middleware.validate_request_data(data)
        self.assertTrue(is_valid)
        self.assertIn("text", sanitized)
        
        # Dangerous data
        data = {"text": "<script>alert('xss')</script>"}
        is_valid, error, sanitized = middleware.validate_request_data(data)
        self.assertTrue(is_valid)  # Should sanitize, not reject
        self.assertNotIn("<script>", sanitized["text"])


if __name__ == "__main__":
    unittest.main()
