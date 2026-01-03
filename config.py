"""
VARIX Configuration - All settings centralized
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Validation helper functions
def get_env_str(key: str, default: str = "", required: bool = False) -> str:
    """Get environment variable as string with validation"""
    value = os.getenv(key, default)
    if required and not value:
        raise ValueError(f"Required environment variable '{key}' is not set")
    return str(value)

def get_env_int(key: str, default: int, required: bool = False) -> int:
    """Get environment variable as integer with validation"""
    value = os.getenv(key)
    if value is None:
        if required:
            raise ValueError(f"Required environment variable '{key}' is not set")
        return default
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"Environment variable '{key}' must be an integer, got '{value}'")

def get_env_bool(key: str, default: bool, required: bool = False) -> bool:
    """Get environment variable as boolean with validation"""
    value = os.getenv(key)
    if value is None:
        if required:
            raise ValueError(f"Required environment variable '{key}' is not set")
        return default
    value_lower = value.lower().strip()
    if value_lower in ("true", "1", "yes", "on"):
        return True
    elif value_lower in ("false", "0", "no", "off"):
        return False
    else:
        raise ValueError(f"Environment variable '{key}' must be a boolean (true/false), got '{value}'")

def validate_path(path: Path, must_exist: bool = False, create_if_missing: bool = False) -> Path:
    """Validate path exists or can be created"""
    if must_exist and not path.exists():
        raise ValueError(f"Required path does not exist: {path}")
    if create_if_missing and not path.exists():
        try:
            path.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise ValueError(f"Cannot create directory {path}: {e}")
    return path

# Load environment variables from .env file
ENV_FILE = Path(__file__).parent / ".env"
if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
else:
    # Use ASCII-safe warning message for Windows compatibility
    try:
        print(f"⚠️  .env file not found at {ENV_FILE}")
    except UnicodeEncodeError:
        print(f"WARNING: .env file not found at {ENV_FILE}")

# API Keys (from environment) - All optional
OPENAI_API_KEY = get_env_str("OPENAI_API_KEY", "")
WEATHER_API_KEY = get_env_str("WEATHER_API_KEY", "")
MEDICAL_API_KEY = get_env_str("MEDICAL_API_KEY", "")
FITNESS_API_KEY = get_env_str("FITNESS_API_KEY", "")
WHATSAPP_API_KEY = get_env_str("WHATSAPP_API_KEY", "")
EMAIL_API_KEY = get_env_str("EMAIL_API_KEY", "")
GMAIL_API_CREDENTIALS = get_env_str("GMAIL_API_CREDENTIALS_JSON", "")
GOOGLE_MAPS_API_KEY = get_env_str("GOOGLE_MAPS_API_KEY", "")

# Application Name
APP_NAME = "VARIX - Multi-Mode AI Assistant"

# Server Configuration
SERVER_HOST = get_env_str("SERVER_HOST", "0.0.0.0")
SERVER_PORT = get_env_int("SERVER_PORT", 8000)
FRONTEND_URL = get_env_str("FRONTEND_URL", "http://localhost:8000")

# Default City for Weather
DEFAULT_CITY = "San Francisco"

# CORS Configuration
CORS_ORIGINS = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:3000",
]

# Paths - Validate and create required directories
PROJECT_ROOT = Path(__file__).parent
BACKEND_DIR = validate_path(PROJECT_ROOT / "backend", must_exist=True)
FRONTEND_DIR = validate_path(PROJECT_ROOT / "frontend", must_exist=True)
DATA_DIR = validate_path(PROJECT_ROOT / "data", create_if_missing=True)
ASSETS_DIR = PROJECT_ROOT / "assets"  # Optional directory, no validation needed
UPLOAD_DIR = validate_path(BACKEND_DIR / "uploads", create_if_missing=True)

# Voice Tones Configuration
VOICE_TONES = {
    "general": {
        "rate": 150,
        "volume": 0.9,
        "description": "Professional, neutral"
    },
    "doctor": {
        "rate": 140,
        "volume": 0.85,
        "description": "Calm, medical"
    },
    "fitness": {
        "rate": 160,
        "volume": 0.95,
        "description": "Motivational, energetic"
    },
    "journal": {
        "rate": 130,
        "volume": 0.8,
        "description": "Warm, empathetic, friendly"
    }
}

# STT Configuration
STT_TIMEOUT = get_env_int("STT_TIMEOUT", 10)  # seconds
STT_PHRASE_LIMIT = get_env_int("STT_PHRASE_LIMIT", 15)  # seconds

# Mode Keywords
MODE_KEYWORDS = {
    "general": [
        "time", "date", "weather", "open", "youtube", "whatsapp",
        "email", "read", "message", "reminder", "briefing", "news",
        "spotify", "browser", "chrome", "firefox", "calculator",
        "what", "who", "where", "when", "how", "tell", "show"
    ],
    "doctor": [
        "fever", "headache", "pain", "cough", "cold", "nausea",
        "bp", "blood pressure", "sugar", "diabetes", "sick", "ill",
        "symptom", "disease", "doctor", "health", "medical", "hospital",
        "prescription", "medicine", "tablet", "treatment", "injury"
    ],
    "fitness": [
        "gym", "workout", "exercise", "calories", "protein", "carbs",
        "weight", "fat loss", "muscle", "strength", "training", "cardio",
        "diet", "nutrition", "supplements", "reps", "sets", "stretch"
    ],
    "journal": [
        "sad", "lonely", "depressed", "feeling", "want to talk",
        "crying", "upset", "angry", "frustrated", "tired", "stressed",
        "anxious", "worried", "scared", "afraid", "mood", "emotion"
    ]
}

# Default Responses
DEFAULT_RESPONSES = {
    "error": "Sorry, I encountered an error. Please try again.",
    "no_mode": "I'm not sure how to help with that. Can you be more specific?",
    "no_input": "I didn't catch that. Please try again.",
}

# Use ASCII-safe message for Windows compatibility
try:
    print("✓ Configuration loaded")
except UnicodeEncodeError:
    print("Configuration loaded")
