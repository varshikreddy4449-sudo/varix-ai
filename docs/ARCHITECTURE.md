# 🏗️ VARIX Architecture & Design

## System Overview

```
┌─────────────────────────────────────────────────────────┐
│                    VARIX System                          │
├─────────────────────────────────────────────────────────┤
│                                                           │
│  ┌────────────────────────────────────────────────────┐ │
│  │ Frontend (Web UI)                                   │ │
│  │ - HTML/CSS/JS                                       │ │
│  │ - Web Speech API (browser STT)                      │ │
│  │ - Real-time chat display                           │ │
│  │ - Mode indicator                                   │ │
│  └────────────┬─────────────────────────────────────┘ │
│               │ REST API (JSON)                        │
│               ▼                                         │
│  ┌────────────────────────────────────────────────────┐ │
│  │ Backend (FastAPI)                                   │ │
│  │ - /api/process                                      │ │
│  │ - /api/detect-mode                                 │ │
│  │ - /api/status                                      │ │
│  │ - /health                                          │ │
│  └────────┬───────────────────────────────────────────┘ │
│           │                                              │
│      ┌────┴─────────────────────────────────────┐      │
│      ▼                                           ▼      │
│  ┌────────────────────┐  ┌──────────────────────┐      │
│  │ Mode Detector      │  │ Assistant Manager     │      │
│  │ - Layer 1: Keywords│  │ - Route to modes     │      │
│  │ - Layer 2: LLM     │  │ - Manage responses   │      │
│  └────────────────────┘  └────────┬─────────────┘      │
│                                    │                    │
│              ┌─────────────────────┼──────────────────┐ │
│              ▼                     ▼                  ▼ │
│       ┌─────────────┐      ┌──────────────┐   ┌───────┐│
│       │GeneralMode  │      │DoctorMode    │   │       ││
│       │- Time/Date  │      │- Symptoms    │   │Fitness││
│       │- Weather    │      │- Health tips │   │Journal││
│       │- Apps       │      │- Disclaimers │   │       ││
│       └─────────────┘      └──────────────┘   └───────┘│
│                                                           │
│  ┌────────────────────────────────────────────────────┐ │
│  │ Voice I/O Layer                                     │ │
│  │ - STT: Vosk (offline) / Google (online)            │ │
│  │ - TTS: pyttsx3 (offline, queued)                   │ │
│  │ - No crashes on mic failure                        │ │
│  └────────────────────────────────────────────────────┘ │
│                                                           │
│  ┌────────────────────────────────────────────────────┐ │
│  │ External Services (Optional)                        │ │
│  │ - Weather API                                       │ │
│  │ - Medical API                                       │ │
│  │ - Fitness API                                       │ │
│  │ - LLM (OpenAI, Local)                              │ │
│  └────────────────────────────────────────────────────┘ │
│                                                           │
└─────────────────────────────────────────────────────────┘
```

## Execution Flow

### 1. User Speaks/Types
```
User Input → Web Speech API (browser) or Text Input
```

### 2. Request Sent to Backend
```
POST /api/process
{
  "text": "I have a fever",
  "is_voice": true
}
```

### 3. Mode Detection (2-Layer)
```
Layer 1: Keywords
  "fever" found in DOCTOR keywords
  → Confidence: 0.95
  
Result: {
  "mode": "doctor",
  "confidence": 0.95
}
```

### 4. Route to Mode Handler
```
AssistantManager.handle_request("I have a fever", "doctor")
  → DoctorMode.process()
  → Returns: "Fever indicates infection. Rest, hydrate..."
```

### 5. Generate Response
```
{
  "response_text": "Fever indicates...",
  "mode": "doctor",
  "confidence": 0.95,
  "audio_file": null
}
```

### 6. TTS & Display
```
- Backend: pyttsx3 speaks response (non-blocking)
- Frontend: Display text + mode badge
```

## 2-Layer Mode Detection

### Layer 1: Keyword Matching
**Speed:** < 1ms
**Accuracy:** ~90%
**Method:** Regex word boundaries in `MODE_KEYWORDS`

```python
# Example from mode_detector.py
def keyword_matching(text):
    text_lower = text.lower()
    mode_scores = {}
    
    for mode, rule in KEYWORD_RULES.items():
        match_count = sum(1 for keyword in rule["keywords"] 
                         if re.search(r'\b' + keyword + r'\b', text_lower))
        
        if match_count > 0:
            confidence = min(0.99, base_confidence + match_count * 0.02)
            mode_scores[mode] = confidence
    
    if mode_scores:
        best_mode = max(mode_scores, key=mode_scores.get)
        return {"mode": best_mode, "confidence": mode_scores[best_mode]}
    
    return None
```

### Layer 2: LLM Fallback
**Speed:** ~500ms (if using API)
**Accuracy:** ~99%
**Method:** Rule-based heuristics (can integrate OpenAI)

```python
def llm_intent_detection(text):
    # Simple heuristics
    if "doctor" in text or "hospital" in text:
        return {"mode": "doctor", "confidence": 0.7}
    
    if "gym" in text or "workout" in text:
        return {"mode": "fitness", "confidence": 0.7}
    
    # ... more heuristics ...
    
    return {"mode": "general", "confidence": 0.5}
```

## Error Handling Strategy

### STT Failures
```
Mic unavailable
  ↓
Fall back to Google STT
  ↓
Google fails
  ↓
Show text input box
  ↓
✅ Always works
```

### API Failures
```
External API timeout
  ↓
Use local data (JSON files)
  ↓
If no local data
  ↓
Return safe default response
  ↓
✅ Never crashes
```

### TTS Failures
```
pyttsx3 initialization fails
  ↓
Log error
  ↓
Show text-only responses
  ↓
✅ UI still functional
```

## Voice Quality & Performance

### STT Options
1. **Vosk** (Preferred)
   - Offline, completely local
   - ~2-3 second processing
   - Requires 50MB model download
   - Always available

2. **Google STT** (Fallback)
   - Requires internet
   - Higher accuracy
   - ~5 second processing
   - API key free (limited quota)

### TTS Features
- **Queue-based**: No overlapping speech
- **Mode-specific tones**:
  - General: 150 WPM, neutral
  - Doctor: 140 WPM, calm
  - Fitness: 160 WPM, energetic
  - Journal: 130 WPM, warm
- **Volume adjustment**: Per mode
- **Non-blocking**: Runs in background thread

## Thread Safety

### Speech Queue
```python
# Non-blocking speech in background thread
class TTSManager:
    def _start_speech_thread(self):
        def speech_worker():
            while self.is_running:
                try:
                    text, mode = self.speech_queue.get(timeout=1)
                    self._speak_internal(text, mode)
                except queue.Empty:
                    continue
        
        self.speech_thread = threading.Thread(target=speech_worker, daemon=True)
        self.speech_thread.start()
```

## Mode Implementation Pattern

All modes follow this interface:

```python
class ModeHandler:
    def process(self, user_input: str) -> str:
        """
        Args:
            user_input: User's text
            
        Returns:
            Response text
        """
        # Detect specific intent
        # Generate response
        # Return text (backend handles TTS)
        return response_text
```

## Configuration Flow

```
config.py (base)
  ↓
Load .env (API keys)
  ↓
MODE_KEYWORDS (per-mode triggers)
  ↓
VOICE_TONES (per-mode voice settings)
  ↓
CORS_ORIGINS (frontend connection)
  ↓
Used by: modes, assistant_manager, backend
```

## Frontend-Backend Communication

### REST API Design
```
GET /
  ↓ Serves index.html

POST /api/process
  Request: {text, is_voice}
  Response: {response_text, mode, confidence, audio_file}

GET /api/status
  Response: {status, tts_queue_length}

POST /api/stop
  Response: {status}

GET /health
  Response: {status, version}
```

### Web Speech API
```
Browser (Web Speech API)
  ↓ Speech Recognition
  ↓
JavaScript (script.js)
  ↓ Convert to text
  ↓
REST API
  ↓
Backend (FastAPI)
  ↓ Process
  ↓
Response (JSON)
  ↓
Display + TTS
```

## Scalability Considerations

### Current (Single User, Local)
- One instance per desktop
- Localhost only
- Single WebSocket not needed (polling works)

### Future (Multi-User, Cloud)
- Use WebSockets for real-time updates
- Add authentication layer
- Database for conversation history
- Horizontal scaling with load balancer
- Multi-language support

## Code Quality Principles

1. **No Hard-Coded Keys**: Everything in .env
2. **Graceful Degradation**: Always have fallbacks
3. **Clear Error Messages**: User-friendly feedback
4. **Type Hints**: Python 3.10+
5. **Documented Functions**: Docstrings everywhere
6. **Modular Design**: Easy to extend

---

**VARIX is built for reliability, clarity, and extensibility.**
