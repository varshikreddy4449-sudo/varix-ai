"""
VARIX Ollama Natural Language Phrasing
Integrates local LLM (Ollama) for human-like phrasing and empathy
Ollama is used ONLY for HOW to say things, not WHAT to say

Architecture:
- Rule Engine decides WHAT to say (decision)
- Ollama decides HOW to say it (phrasing)
- Ollama does NOT make decisions, store memory, or override rules
"""

import requests
import json
from typing import Optional, Dict
from utils.context_engine import get_context_engine


# Ollama configuration
OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3"  # Default model, can be changed
OLLAMA_TIMEOUT = 5.0  # Timeout in seconds (increased from 3.0 for better reliability)
OLLAMA_ENABLED = True  # Can be disabled if Ollama is not available


# Global Ollama client state (initialized once, reused)
_ollama_initialized = False
_ollama_available = False


def _check_ollama_availability() -> bool:
    """
    Check if Ollama is available and responsive
    
    Returns:
        True if Ollama is available, False otherwise
    """
    try:
        response = requests.get(
            f"{OLLAMA_URL}/api/tags",
            timeout=2.0
        )
        return response.status_code == 200
    except Exception:
        return False


def _initialize_ollama():
    """Initialize Ollama client (called once, reused)"""
    global _ollama_initialized, _ollama_available
    
    if _ollama_initialized:
        return
    
    _ollama_initialized = True
    
    if not OLLAMA_ENABLED:
        _ollama_available = False
        return
    
    # Check if Ollama is available
    _ollama_available = _check_ollama_availability()
    
    if _ollama_available:
        try:
            print("Ollama LLM initialized (localhost:11434)")
        except UnicodeEncodeError:
            print("Ollama LLM initialized (localhost:11434)")
    else:
        try:
            print("Ollama not available (using fallback responses)")
        except UnicodeEncodeError:
            print("Ollama not available (using fallback responses)")


def _build_phrasing_prompt(
    decision_summary: str,
    context_snapshot: Dict,
    user_intent: str,
    base_response: str
) -> str:
    """
    Build the fixed prompt template for Ollama
    
    Args:
        decision_summary: What VARIX decided to say (from rule engine)
        context_snapshot: Small context (sleep, workout, mood, time)
        user_intent: Short user intent description
        base_response: The base response text to rephrase
        
    Returns:
        Formatted prompt string
    """
    # Format context snapshot as readable text
    context_text = f"Time: {context_snapshot.get('time_of_day', 'unknown')}, "
    context_text += f"Day: {context_snapshot.get('day_type', 'unknown')}"
    
    sleep_hours = context_snapshot.get('sleep_hours')
    if sleep_hours is not None:
        context_text += f", Sleep: {sleep_hours:.1f} hours"
    
    last_workout = context_snapshot.get('last_workout_type')
    if last_workout:
        context_text += f", Last workout: {last_workout}"
    
    mood_keywords = context_snapshot.get('mood_keywords', [])
    if mood_keywords:
        context_text += f", Mood: {', '.join(mood_keywords[:3])}"
    
    # Build prompt using fixed template
    prompt = f"""You are VARIX, a calm, intelligent personal assistant.
Speak naturally, briefly, and empathetically.

Decision:
{decision_summary}

User context:
{context_text}

User intent:
{user_intent}

Current response to rephrase:
{base_response}

Rules:
- Do not add new advice
- Do not contradict the decision
- Do not mention rules or systems
- Sound human, not robotic
- Keep it brief (1-2 sentences)
- Be empathetic and natural
- Output plain text only (no markdown, no emojis)

Rephrase the current response to sound more natural and human while keeping the same meaning:"""
    
    return prompt


def phrase_response(
    base_response: str,
    user_input: str,
    mode: str = "general"
) -> str:
    """
    Use Ollama to rephrase response for natural, human-like language
    
    This function:
    1. Takes the decision (base_response from rule engine)
    2. Gets small context snapshot
    3. Sends to Ollama for phrasing
    4. Returns phrased response OR falls back to base_response
    
    Args:
        base_response: The response text to phrase (from rule engine)
        user_input: Original user input (for intent extraction)
        mode: Current mode (general, fitness, doctor, journal)
        
    Returns:
        Phrased response (if Ollama succeeds) or base_response (if Ollama fails)
    """
    global _ollama_available
    
    # Initialize Ollama (only once)
    _initialize_ollama()
    
    # If Ollama is not available, return base response immediately
    if not _ollama_available or not OLLAMA_ENABLED:
        return base_response
    
    # Don't phrase empty responses
    if not base_response or not base_response.strip():
        return base_response
    
    try:
        # Get small context snapshot (not full memory)
        context_engine = get_context_engine()
        context_snapshot = context_engine.get_context_snapshot()
        
        # Extract short user intent
        user_intent = user_input.strip()[:100]  # First 100 chars only
        
        # Decision summary is the base response (what VARIX decided to say)
        decision_summary = base_response.strip()[:200]  # First 200 chars
        
        # Build prompt
        prompt = _build_phrasing_prompt(
            decision_summary=decision_summary,
            context_snapshot=context_snapshot,
            user_intent=user_intent,
            base_response=base_response
        )
        
        # Call Ollama API (with timeout)
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,  # Balanced creativity
                    "max_tokens": 150,  # Keep responses brief
                }
            },
            timeout=OLLAMA_TIMEOUT
        )
        
        # Check response
        if response.status_code != 200:
            return base_response
        
        # Parse Ollama response
        result = response.json()
        phrased_text = result.get("response", "").strip()
        
        # Validate response
        if not phrased_text:
            return base_response
        
        # Clean up response (remove markdown, emojis, extra whitespace)
        phrased_text = phrased_text.replace("**", "").replace("*", "")
        phrased_text = phrased_text.replace("_", "")
        # Remove common emojis (simple approach)
        phrased_text = ''.join(char for char in phrased_text if ord(char) < 128)
        phrased_text = phrased_text.strip()
        
        # Ensure response is not too long (safety check)
        if len(phrased_text) > 500:
            phrased_text = phrased_text[:500].rsplit('.', 1)[0] + '.'
        
        # Return phrased response
        return phrased_text if phrased_text else base_response
        
    except requests.exceptions.Timeout:
        # Timeout: fall back to base response
        return base_response
    except requests.exceptions.ConnectionError:
        # Ollama not reachable: disable for future calls
        _ollama_available = False
        return base_response
    except Exception as e:
        # Any error: fall back to base response (never crash)
        print(f"[Ollama] Error (non-critical): {e}")
        return base_response


def is_ollama_available() -> bool:
    """
    Check if Ollama is available
    
    Returns:
        True if Ollama is available and initialized, False otherwise
    """
    _initialize_ollama()
    return _ollama_available

