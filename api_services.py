"""
VARIX API Services Integration
Placeholder for external API integrations (Weather, Medical, Fitness, Journal)
"""

import os
import time
import requests
from typing import Dict, Optional
from config import WEATHER_API_KEY, MEDICAL_API_KEY, FITNESS_API_KEY, OPENAI_API_KEY

# Simple rate limiting using time-based guards (no external libs)
# Track last call time per function
_rate_limit_timestamps: Dict[str, float] = {}
RATE_LIMIT_SECONDS = 1.0  # Minimum seconds between calls per function

def _check_rate_limit(function_name: str) -> bool:
    """Check if function can be called (rate limiting)"""
    current_time = time.time()
    last_call = _rate_limit_timestamps.get(function_name, 0)
    
    if current_time - last_call < RATE_LIMIT_SECONDS:
        return False
    
    _rate_limit_timestamps[function_name] = current_time
    return True

def get_weather(city: str = "San Francisco") -> str:
    """
    Fetch weather information
    Requires WEATHER_API_KEY in .env (e.g., OpenWeatherMap)
    """
    if not WEATHER_API_KEY:
        return "Weather service requires API key. Set WEATHER_API_KEY in .env file."
    
    # Rate limiting check
    if not _check_rate_limit("get_weather"):
        return "Weather service is rate limited. Please wait a moment and try again."
    
    try:
        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            try:
                data = response.json()
                temp = data.get("main", {}).get("temp", "N/A")
                desc = data.get("weather", [{}])[0].get("description", "unknown conditions")
                return f"The weather in {city} is {desc} with a temperature of {temp}°C."
            except (KeyError, IndexError, ValueError) as e:
                return f"Could not parse weather data for {city}: Invalid response format."
        else:
            return f"Could not fetch weather for {city}. API returned status {response.status_code}."
    
    except requests.exceptions.Timeout:
        return f"Weather service timeout for {city}. Please try again later."
    except requests.exceptions.ConnectionError:
        return f"Weather service connection error for {city}. Check your internet connection."
    except requests.exceptions.RequestException as e:
        return f"Weather service error for {city}: {str(e)}"
    except Exception as e:
        return f"Unexpected error fetching weather for {city}: {str(e)}"

def get_medical_info(query: str) -> str:
    """
    Fetch medical information
    STATUS: UNUSED - API integration not implemented
    This function is a placeholder and is not currently called by any active code.
    """
    # UNUSED API - Safe stub only
    return f"I cannot provide medical information for '{query}'. Medical API integration is not yet implemented. Please consult a healthcare professional for medical advice."

def get_fitness_info(query: str) -> str:
    """
    Fetch fitness/exercise information
    STATUS: UNUSED - API integration not implemented
    This function is a placeholder and is not currently called by any active code.
    """
    # UNUSED API - Safe stub only
    return f"I cannot provide fitness information for '{query}'. Fitness API integration is not yet implemented. Please consult a fitness professional or use a dedicated fitness app."

def get_llm_response(query: str) -> str:
    """
    Get response from LLM (OpenAI or similar)
    STATUS: UNUSED - API integration not implemented
    This function is a placeholder and is not currently called by any active code.
    """
    # UNUSED API - Safe stub only
    return f"I cannot process the request '{query}' with LLM. LLM API integration is not yet implemented."
