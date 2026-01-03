"""
VARIX Mode Detector - 2-Layer Intent Detection
Layer 1: Rule-based keyword matching (fast)
Layer 2: LLM-based fallback (accurate)
"""

import re
from typing import Dict

# Layer 1: Keyword Rules for Fast Detection
KEYWORD_RULES = {
    "general": {
        "keywords": [
            "time", "date", "weather", "open", "youtube", "whatsapp", 
            "email", "read", "message", "reminder", "briefing", "news",
            "spotify", "browser", "chrome", "firefox", "calculator",
            "what", "who", "where", "when", "how", "tell me", "show me",
            "find", "nearest", "hospital", "restaurant", "atm", "petrol",
            "gas", "bunk", "pharmacy", "store", "shop", "near me", "around me",
            "how far", "distance", "directions", "navigate", "call", "phone",
            "appointment", "meeting", "schedule", "i went", "i did", "i studied",
            "daily briefing", "brief me", "what do i have", "what did i do",
            "recall", "remember"
        ],
        "confidence": 0.9
    },
    "doctor": {
        "keywords": [
            "fever", "headache", "pain", "cough", "cold", "nausea",
            "bp", "blood pressure", "sugar", "diabetes", "sick", "ill",
            "symptom", "disease", "doctor", "health", "medical", "hospital",
            "prescription", "medicine", "tablet", "treatment", "injury",
            "hurt", "hurts", "ache", "sore", "swollen", "infected"
        ],
        "confidence": 0.95
    },
    "fitness": {
        "keywords": [
            "gym", "workout", "exercise", "calories", "protein", "carbs",
            "weight", "fat loss", "muscle", "strength", "training", "cardio",
            "diet", "nutrition", "supplements", "reps", "sets", "bench press",
            "squat", "running", "jogging", "yoga", "stretch", "bicep", "tricep",
            "abs", "chest", "legs", "back", "fitness", "fit", "lean", "bulk"
        ],
        "confidence": 0.95
    },
    "journal": {
        "keywords": [
            "sad", "lonely", "depressed", "feeling low", "want to talk",
            "crying", "upset", "angry", "frustrated", "tired", "stressed",
            "anxious", "worried", "scared", "afraid", "feeling", "mood",
            "emotion", "talk", "listen", "help", "support", "friend",
            "need", "please", "sorry", "love", "happy", "unhappy"
        ],
        "confidence": 0.85
    }
}

def keyword_matching(text: str) -> Dict[str, float]:
    """
    Layer 1: Fast keyword-based mode detection
    
    Returns:
        dict: {"mode": str, "confidence": float}
    """
    text_lower = text.lower()
    mode_scores = {}
    
    for mode, rule in KEYWORD_RULES.items():
        match_count = 0
        for keyword in rule["keywords"]:
            # Match whole words only
            if re.search(r'\b' + re.escape(keyword) + r'\b', text_lower):
                match_count += 1
        
        if match_count > 0:
            # Normalize confidence based on keyword hits
            base_confidence = rule["confidence"]
            # Boost confidence with multiple matches
            confidence = min(0.99, base_confidence + (match_count * 0.02))
            mode_scores[mode] = confidence
    
    if mode_scores:
        best_mode = max(mode_scores, key=mode_scores.get)
        return {
            "mode": best_mode,
            "confidence": mode_scores[best_mode]
        }
    
    return None

def llm_intent_detection(text: str) -> Dict[str, float]:
    """
    Layer 2: LLM-based intent detection (fallback)
    
    This is a simplified rule-based fallback.
    In production, integrate with OpenAI GPT or similar.
    
    Returns:
        dict: {"mode": str, "confidence": float}
    """
    text_lower = text.lower()
    
    # Simple heuristics for when keywords don't match clearly
    
    # Check for medical/health intent
    if any(word in text_lower for word in ["doctor", "hospital", "medical", "health"]):
        return {"mode": "doctor", "confidence": 0.7}
    
    # Check for fitness/gym intent
    if any(word in text_lower for word in ["gym", "workout", "exercise", "fitness"]):
        return {"mode": "fitness", "confidence": 0.7}
    
    # Check for emotional/journal intent
    if any(word in text_lower for word in ["sad", "lonely", "talk", "feeling", "help"]):
        return {"mode": "journal", "confidence": 0.7}
    
    # Check for action/utility intent (general)
    if any(word in text_lower for word in ["open", "show", "read", "tell", "what", "how"]):
        return {"mode": "general", "confidence": 0.65}
    
    # Default to general mode
    return {"mode": "general", "confidence": 0.5}

def detect_mode(user_input: str) -> Dict[str, float]:
    """
    Main entry point for mode detection
    Uses 2-layer approach: Keywords first, then LLM fallback
    
    Args:
        user_input (str): User's text input
    
    Returns:
        dict: {
            "mode": "general|doctor|fitness|journal",
            "confidence": 0.0-1.0
        }
    """
    if not user_input or not user_input.strip():
        return {"mode": "general", "confidence": 0.5}
    
    # Layer 1: Keyword matching (fast)
    result = keyword_matching(user_input)
    if result and result["confidence"] > 0.8:
        # Mode detection complete (no announcement to user)
        return result
    
    # Layer 2: LLM fallback (accurate)
    result = llm_intent_detection(user_input)
    # Mode detection complete (no announcement to user)
    return result
