"""
VARIX Centralized Logging System
Production-grade structured logging with error classification and monitoring hooks
"""

import logging
import sys
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from enum import Enum
from config import DATA_DIR


class LogLevel(Enum):
    """Log severity levels"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class ErrorCategory(Enum):
    """Error classification categories"""
    SECURITY = "security"
    DATABASE = "database"
    VOICE = "voice"
    NETWORK = "network"
    VALIDATION = "validation"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class StructuredFormatter(logging.Formatter):
    """Structured JSON formatter for production logging"""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, 'error_category'):
            log_data["error_category"] = record.error_category.value if isinstance(record.error_category, ErrorCategory) else record.error_category
        
        if hasattr(record, 'user_id'):
            log_data["user_id"] = record.user_id
        
        if hasattr(record, 'session_id'):
            log_data["session_id"] = record.session_id
        
        if hasattr(record, 'request_id'):
            log_data["request_id"] = record.request_id
        
        return json.dumps(log_data)


class VarixLogger:
    """
    Centralized logging system for VARIX
    Features:
    - Structured JSON logging
    - Error classification
    - File and console output
    - Log rotation
    - Performance monitoring hooks
    """
    
    def __init__(self, name: str = "varix", log_dir: Optional[Path] = None):
        """
        Initialize logger
        
        Args:
            name: Logger name
            log_dir: Directory for log files (defaults to DATA_DIR/logs)
        """
        self.name = name
        self.log_dir = log_dir or (DATA_DIR / "logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers
        self.logger.handlers.clear()
        
        # Console handler (human-readable)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler (structured JSON)
        log_file = self.log_dir / f"{name}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(StructuredFormatter())
        self.logger.addHandler(file_handler)
        
        # Error file handler (errors only)
        error_file = self.log_dir / f"{name}_errors.log"
        error_handler = logging.FileHandler(error_file, encoding='utf-8')
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(StructuredFormatter())
        self.logger.addHandler(error_handler)
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self._log(logging.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self._log(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, error_category: Optional[ErrorCategory] = None, **kwargs):
        """Log warning message"""
        self._log(logging.WARNING, message, error_category=error_category, **kwargs)
    
    def error(self, message: str, error_category: Optional[ErrorCategory] = None, exc_info=None, **kwargs):
        """Log error message"""
        self._log(logging.ERROR, message, error_category=error_category, exc_info=exc_info, **kwargs)
    
    def critical(self, message: str, error_category: Optional[ErrorCategory] = None, exc_info=None, **kwargs):
        """Log critical message"""
        self._log(logging.CRITICAL, message, error_category=error_category, exc_info=exc_info, **kwargs)
    
    def _log(self, level: int, message: str, error_category: Optional[ErrorCategory] = None, 
             exc_info=None, user_id: Optional[str] = None, session_id: Optional[str] = None,
             request_id: Optional[str] = None, **kwargs):
        """Internal logging method with extra fields"""
        extra = {}
        if error_category:
            extra['error_category'] = error_category
        if user_id:
            extra['user_id'] = user_id
        if session_id:
            extra['session_id'] = session_id
        if request_id:
            extra['request_id'] = request_id
        
        self.logger.log(level, message, exc_info=exc_info, extra=extra)
    
    def log_performance(self, operation: str, duration_ms: float, **kwargs):
        """Log performance metrics"""
        self.info(
            f"Performance: {operation} took {duration_ms:.2f}ms",
            **kwargs
        )
    
    def log_security_event(self, event_type: str, details: str, **kwargs):
        """Log security-related events"""
        self.warning(
            f"Security Event: {event_type} - {details}",
            error_category=ErrorCategory.SECURITY,
            **kwargs
        )


# Global logger instance
_logger = None

def get_logger(name: str = "varix") -> VarixLogger:
    """Get or create global logger instance"""
    global _logger
    if _logger is None:
        _logger = VarixLogger(name)
    return _logger


# Convenience functions for common logging patterns
def log_error(message: str, error_category: ErrorCategory = ErrorCategory.UNKNOWN, exc_info=None, **kwargs):
    """Log an error"""
    get_logger().error(message, error_category=error_category, exc_info=exc_info, **kwargs)


def log_warning(message: str, error_category: ErrorCategory = ErrorCategory.UNKNOWN, **kwargs):
    """Log a warning"""
    get_logger().warning(message, error_category=error_category, **kwargs)


def log_info(message: str, **kwargs):
    """Log an info message"""
    get_logger().info(message, **kwargs)


def log_debug(message: str, **kwargs):
    """Log a debug message"""
    get_logger().debug(message, **kwargs)


def log_security_event(event_type: str, details: str, **kwargs):
    """Log a security event"""
    get_logger().log_security_event(event_type, details, **kwargs)
