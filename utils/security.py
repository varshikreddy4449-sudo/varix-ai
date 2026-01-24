"""
VARIX Security Layer - Input Validation, Sanitization, and Security Utilities
Production-grade security middleware for all user inputs
"""

import re
import os
from pathlib import Path
from typing import Optional, List, Tuple
from urllib.parse import quote, unquote


class SecurityValidator:
    """
    Centralized security validation and sanitization
    Prevents injection attacks, path traversal, and unsafe operations
    """
    
    # Allowed characters for text input (alphanumeric, spaces, common punctuation)
    SAFE_TEXT_PATTERN = re.compile(r'^[a-zA-Z0-9\s\.,!?;:\-\'\"()]+$')
    
    # Maximum input lengths
    MAX_TEXT_LENGTH = 10000
    MAX_FILENAME_LENGTH = 255
    MAX_PATH_DEPTH = 10
    
    # Allowed file extensions for uploads
    ALLOWED_AUDIO_EXTENSIONS = {'.wav', '.mp3', '.ogg', '.flac', '.m4a'}
    
    # Dangerous patterns to block
    DANGEROUS_PATTERNS = [
        r'\.\./',  # Path traversal
        r'\.\.\\',  # Windows path traversal
        r'[;&|`$]',  # Command injection
        r'<script',  # XSS
        r'javascript:',  # XSS
        r'eval\s*\(',  # Code injection
        r'exec\s*\(',  # Code injection
        r'__import__',  # Python import injection
    ]
    
    @staticmethod
    def sanitize_text(text: str, max_length: Optional[int] = None) -> str:
        """
        Sanitize user text input
        
        Args:
            text: Raw user input
            max_length: Maximum allowed length (defaults to MAX_TEXT_LENGTH)
            
        Returns:
            Sanitized text
        """
        if not text:
            return ""
        
        # Remove null bytes
        text = text.replace('\x00', '')
        
        # Strip whitespace
        text = text.strip()
        
        # Enforce length limit
        max_len = max_length or SecurityValidator.MAX_TEXT_LENGTH
        if len(text) > max_len:
            text = text[:max_len]
        
        # Remove dangerous patterns
        for pattern in SecurityValidator.DANGEROUS_PATTERNS:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        return text
    
    @staticmethod
    def validate_text(text: str, allow_empty: bool = False) -> Tuple[bool, Optional[str]]:
        """
        Validate text input
        
        Args:
            text: Text to validate
            allow_empty: Whether empty strings are allowed
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not text:
            if allow_empty:
                return True, None
            return False, "Input cannot be empty"
        
        if len(text) > SecurityValidator.MAX_TEXT_LENGTH:
            return False, f"Input exceeds maximum length of {SecurityValidator.MAX_TEXT_LENGTH} characters"
        
        # Check for dangerous patterns
        for pattern in SecurityValidator.DANGEROUS_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return False, "Input contains potentially dangerous content"
        
        return True, None
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename to prevent path traversal and injection
        
        Args:
            filename: Raw filename
            
        Returns:
            Sanitized filename
        """
        if not filename:
            return "unnamed"
        
        # Remove path components
        filename = os.path.basename(filename)
        
        # Remove dangerous characters
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        
        # Limit length
        if len(filename) > SecurityValidator.MAX_FILENAME_LENGTH:
            name, ext = os.path.splitext(filename)
            filename = name[:SecurityValidator.MAX_FILENAME_LENGTH - len(ext)] + ext
        
        return filename or "unnamed"
    
    @staticmethod
    def validate_path(path: Path, base_dir: Path, must_exist: bool = False) -> Tuple[bool, Optional[str], Optional[Path]]:
        """
        Validate and sanitize file path to prevent directory traversal
        
        Args:
            path: Path to validate
            base_dir: Base directory (all paths must be within this)
            must_exist: Whether the path must exist
            
        Returns:
            Tuple of (is_valid, error_message, sanitized_path)
        """
        try:
            # Resolve to absolute path
            abs_path = path.resolve()
            abs_base = base_dir.resolve()
            
            # Ensure path is within base directory
            try:
                abs_path.relative_to(abs_base)
            except ValueError:
                return False, "Path traversal detected", None
            
            # Check depth
            depth = len(abs_path.parts) - len(abs_base.parts)
            if depth > SecurityValidator.MAX_PATH_DEPTH:
                return False, f"Path depth exceeds maximum of {SecurityValidator.MAX_PATH_DEPTH}", None
            
            # Check if must exist
            if must_exist and not abs_path.exists():
                return False, "Path does not exist", None
            
            return True, None, abs_path
            
        except Exception as e:
            return False, f"Path validation error: {str(e)}", None
    
    @staticmethod
    def validate_file_extension(filename: str, allowed_extensions: Optional[set] = None) -> Tuple[bool, Optional[str]]:
        """
        Validate file extension
        
        Args:
            filename: Filename to check
            allowed_extensions: Set of allowed extensions (defaults to ALLOWED_AUDIO_EXTENSIONS)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not filename:
            return False, "Filename cannot be empty"
        
        ext = Path(filename).suffix.lower()
        allowed = allowed_extensions or SecurityValidator.ALLOWED_AUDIO_EXTENSIONS
        
        if ext not in allowed:
            return False, f"File extension '{ext}' is not allowed"
        
        return True, None
    
    @staticmethod
    def sanitize_sql_identifier(identifier: str) -> str:
        """
        Sanitize SQL identifier (table/column names)
        Only allows alphanumeric and underscores
        
        Args:
            identifier: SQL identifier to sanitize
            
        Returns:
            Sanitized identifier
        """
        if not identifier:
            return ""
        
        # Only allow alphanumeric and underscores
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '', identifier)
        
        # Ensure it doesn't start with a number
        if sanitized and sanitized[0].isdigit():
            sanitized = '_' + sanitized
        
        return sanitized
    
    @staticmethod
    def validate_date_string(date_str: str) -> Tuple[bool, Optional[str]]:
        """
        Validate date string format (YYYY-MM-DD)
        
        Args:
            date_str: Date string to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not date_str:
            return False, "Date string cannot be empty"
        
        # Check format
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
            return False, "Date must be in YYYY-MM-DD format"
        
        # Validate date values
        try:
            from datetime import datetime
            datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            return False, "Invalid date"
        
        return True, None
    
    @staticmethod
    def validate_time_string(time_str: str) -> Tuple[bool, Optional[str]]:
        """
        Validate time string format (HH:MM)
        
        Args:
            time_str: Time string to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not time_str:
            return False, "Time string cannot be empty"
        
        # Check format
        if not re.match(r'^\d{2}:\d{2}$', time_str):
            return False, "Time must be in HH:MM format"
        
        # Validate time values
        try:
            hour, minute = map(int, time_str.split(':'))
            if not (0 <= hour < 24 and 0 <= minute < 60):
                return False, "Invalid time values"
        except ValueError:
            return False, "Invalid time format"
        
        return True, None


class SecurityMiddleware:
    """
    Security middleware for FastAPI requests
    Validates and sanitizes all incoming requests
    """
    
    @staticmethod
    def validate_request_data(data: dict) -> Tuple[bool, Optional[str], dict]:
        """
        Validate and sanitize request data
        
        Args:
            data: Request data dictionary
            
        Returns:
            Tuple of (is_valid, error_message, sanitized_data)
        """
        sanitized = {}
        validator = SecurityValidator()
        
        # Validate text field
        if 'text' in data:
            text = data.get('text', '')
            is_valid, error = validator.validate_text(text, allow_empty=False)
            if not is_valid:
                return False, error, {}
            sanitized['text'] = validator.sanitize_text(text)
        
        # Validate other fields
        for key, value in data.items():
            if key == 'text':
                continue  # Already handled
            
            if isinstance(value, str):
                sanitized[key] = validator.sanitize_text(value)
            else:
                sanitized[key] = value
        
        return True, None, sanitized


# Global validator instance
_security_validator = None

def get_security_validator() -> SecurityValidator:
    """Get global SecurityValidator instance"""
    global _security_validator
    if _security_validator is None:
        _security_validator = SecurityValidator()
    return _security_validator
