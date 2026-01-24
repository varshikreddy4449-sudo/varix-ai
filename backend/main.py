"""
VARIX Backend Server - FastAPI Application
Multi-mode AI Assistant with Intent Detection
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sys
import os
from pathlib import Path
from typing import Optional
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from assistant_manager import AssistantManager
from mode_detector import detect_mode
from voice_output import get_tts_manager
from voice_input import transcribe_audio_file
from utils.security import SecurityValidator, SecurityMiddleware
from utils.logging_system import get_logger, ErrorCategory, log_security_event
from utils.session_manager import get_session_manager, set_request_context, get_request_context
import tempfile
import uuid

# Initialize FastAPI app
app = FastAPI(
    title="VARIX - Multi-mode AI Assistant",
    description="A complete AI assistant with automatic mode detection",
    version="1.0.0"
)

# Enable CORS for API access - RESTRICTED to localhost only for security
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:*", "http://127.0.0.1:*"],  # Localhost only
    allow_credentials=True,
    allow_methods=["GET", "POST"],  # Only necessary methods
    allow_headers=["Content-Type", "Authorization"],  # Only necessary headers
)

# Initialize managers
assistant_manager = AssistantManager()
tts_manager = get_tts_manager()  # Use global TTS instance
security_validator = SecurityValidator()
logger = get_logger("backend")
session_manager = get_session_manager()

# Initialize and start reminder manager (SQLite-based)
from core.reminder_manager import get_reminder_manager
from core.reminder_scheduler import get_scheduler
from ui.reminder_popup import show_reminder_popup

# Get reminder manager
reminder_manager = get_reminder_manager()

# Define callback for speaking reminders
def speak_reminder(text: str):
    """Speak reminder text using TTS"""
    try:
        tts_manager.speak(f"Reminder: {text}", "general")
        print(f"[REMINDER TTS] Spoke: {text}")
    except Exception as e:
        print(f"[ERROR] Failed to speak reminder: {e}")

# Define callback for showing reminder popup
# Note: Frontend now handles popups, so this is just for logging
def show_reminder_popup_callback(text: str, remind_time):
    """Log reminder trigger (frontend will show popup via polling)"""
    try:
        from datetime import datetime
        # Ensure remind_time is a datetime object
        if not isinstance(remind_time, datetime):
            remind_time = datetime.now()
        print(f"[REMINDER TRIGGERED] {text} at {remind_time.strftime('%I:%M %p')}")
        # Frontend will pick this up via /api/reminders/due polling
    except Exception as e:
        print(f"[ERROR] Failed to log reminder: {e}")

# Start reminder scheduler with callbacks
scheduler = get_scheduler(speak_callback=speak_reminder, popup_callback=show_reminder_popup_callback)
scheduler.start()
print("[OK] Reminder scheduler started with TTS and popup callbacks")

# Pydantic models for request/response
class UserInput(BaseModel):
    text: str
    is_voice: bool = False
    frontend_mode: str | None = None  # Optional hint (for future frontend integration)

class ModeDetectionResponse(BaseModel):
    mode: str
    confidence: float

class AssistantResponse(BaseModel):
    response_text: str
    mode: str
    confidence: float
    audio_file: str | None = None

class StatusResponse(BaseModel):
    status: str
    tts_queue_length: int

# Paths for serving static files
frontend_dir = Path(__file__).parent.parent / "frontend"

# API Endpoints

@app.get("/api/info")
async def api_info_endpoint():
    """API information endpoint (separate from root to allow frontend serving)"""
    return {
        "service": "VARIX Backend API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "/api/process": "Process user input",
            "/api/detect-mode": "Detect user intent mode",
            "/api/voice": "Process voice input",
            "/api/status": "Get system status",
            "/api/reminders": "Get all reminders",
            "/api/reminders/due": "Get due reminders",
            "/health": "Health check",
            "/docs": "Interactive API documentation"
        }
    }

@app.get("/api")
async def api_info():
    """API information endpoint"""
    return {
        "service": "VARIX Backend API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "/api/process": "Process user input",
            "/api/detect-mode": "Detect user intent mode",
            "/api/voice": "Process voice input",
            "/api/status": "Get system status",
            "/api/reminders": "Get all reminders",
            "/api/reminders/due": "Get due reminders",
            "/health": "Health check",
            "/docs": "Interactive API documentation"
        }
    }

@app.post("/api/detect-mode", response_model=ModeDetectionResponse)
async def detect_user_mode(input_data: UserInput, request: Request):
    """
    Detect the appropriate mode for user input
    
    Layer 1: Keyword-based detection (fast)
    Layer 2: LLM-based detection (fallback, accurate)
    """
    # Set request context
    context = get_request_context()
    set_request_context(**context)
    
    try:
        # Validate and sanitize input
        is_valid, error_msg = security_validator.validate_text(input_data.text)
        if not is_valid:
            log_security_event("invalid_input", f"Mode detection: {error_msg}", **context)
            raise HTTPException(status_code=400, detail=error_msg)
        
        sanitized_text = security_validator.sanitize_text(input_data.text)
        mode_result = detect_mode(sanitized_text)
        
        logger.info(f"Mode detected: {mode_result['mode']} (confidence: {mode_result['confidence']})", **context)
        
        return ModeDetectionResponse(
            mode=mode_result["mode"],
            confidence=mode_result["confidence"]
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Mode detection error",
            error_category=ErrorCategory.SYSTEM,
            exc_info=e,
            **context
        )
        raise HTTPException(status_code=500, detail="Mode detection failed")

@app.post("/api/process", response_model=AssistantResponse)
async def process_user_input(input_data: UserInput, request: Request):
    """
    Main endpoint: Detect mode → Route to handler → Generate response → Speak
    """
    # Set request context
    context = get_request_context()
    set_request_context(**context)
    
    try:
        # Input validation and sanitization
        is_valid, error_msg = security_validator.validate_text(input_data.text)
        if not is_valid:
            log_security_event("invalid_input", f"Process request: {error_msg}", **context)
            return AssistantResponse(
                response_text="Please provide a valid input.",
                mode="general",
                confidence=0.0,
                audio_file=None
            )
        
        sanitized_text = security_validator.sanitize_text(input_data.text)
        
        # Step 1: Detect mode
        mode_result = detect_mode(sanitized_text)
        mode = mode_result["mode"]
        confidence = mode_result["confidence"]
        
        logger.info(f"Processing request in {mode} mode", **context)
        
        # Step 2: Route to appropriate mode handler
        response_text = assistant_manager.handle_request(sanitized_text, mode)
        
        # Step 3: Generate speech (non-blocking, queue-based)
        audio_file = None
        try:
            tts_manager.speak(response_text, mode)
        except Exception as tts_error:
            logger.warning(
                "TTS error (non-critical)",
                error_category=ErrorCategory.VOICE,
                exc_info=tts_error,
                **context
            )
            # Continue without TTS - response still returned
        
        return AssistantResponse(
            response_text=response_text,
            mode=mode,
            confidence=confidence,
            audio_file=audio_file
        )
    
    except Exception as e:
        logger.error(
            "Processing error",
            error_category=ErrorCategory.SYSTEM,
            exc_info=e,
            **context
        )
        # Return friendly error instead of raising exception
        return AssistantResponse(
            response_text="I encountered an issue processing that. Please try again or rephrase your request.",
            mode="general",
            confidence=0.0,
            audio_file=None
        )

@app.get("/api/status", response_model=StatusResponse)
async def get_status():
    """Get current system status"""
    qlen = 0
    try:
        if hasattr(tts_manager, 'speech_queue') and tts_manager.speech_queue is not None:
            qlen = tts_manager.speech_queue.qsize()
    except Exception:
        qlen = 0

    return StatusResponse(
        status="ready",
        tts_queue_length=qlen
    )

@app.post("/api/stop")
async def stop_speech():
    """Stop current speech playback"""
    try:
        tts_manager.stop()
        return {"status": "speech stopped"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stop failed: {str(e)}")


@app.post("/api/voice", response_model=AssistantResponse)
async def process_voice_upload(file: UploadFile = File(...), request: Request = None):
    """Accept an uploaded audio file (wav) and transcribe it, then process like text input"""
    # Set request context
    context = get_request_context()
    set_request_context(**context)
    
    try:
        # Validate filename
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename required")
        
        sanitized_filename = security_validator.sanitize_filename(file.filename)
        
        # Validate file extension
        is_valid, error_msg = security_validator.validate_file_extension(sanitized_filename)
        if not is_valid:
            log_security_event("invalid_file_extension", error_msg, **context)
            raise HTTPException(status_code=400, detail=error_msg)
        
        # Save uploaded file to a temp file with validated path
        suffix = Path(sanitized_filename).suffix or ".wav"
        temp_dir = Path(tempfile.gettempdir())
        is_valid, error_msg, safe_path = security_validator.validate_path(
            temp_dir / f"varix_upload_{uuid.uuid4()}{suffix}",
            temp_dir,
            must_exist=False
        )
        
        if not is_valid:
            log_security_event("path_validation_failed", error_msg, **context)
            raise HTTPException(status_code=400, detail="Invalid file path")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, dir=temp_dir) as tmp:
            content = await file.read()
            # Limit file size (10MB max)
            if len(content) > 10 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="File too large (max 10MB)")
            tmp.write(content)
            tmp_path = tmp.name

        # Transcribe
        text = transcribe_audio_file(tmp_path)

        # Cleanup temp file
        try:
            Path(tmp_path).unlink()
        except Exception:
            pass

        if not text:
            # Graceful fallback when transcription fails: return friendly assistant prompt
            fallback_text = "I couldn't transcribe the audio. Please type your message or check microphone/STT configuration."
            # Detect mode from fallback_text (default to general)
            mode_result = detect_mode(fallback_text)
            mode = mode_result["mode"]
            confidence = mode_result["confidence"]

            # Speak fallback guidance
            try:
                tts_manager.speak(fallback_text, mode)
            except Exception:
                pass

            return AssistantResponse(
                response_text=fallback_text,
                mode=mode,
                confidence=confidence,
                audio_file=None
            )

        # Use same processing flow
        mode_result = detect_mode(text)
        mode = mode_result["mode"]
        confidence = mode_result["confidence"]

        response_text = assistant_manager.handle_request(text, mode)

        tts_manager.speak(response_text, mode)

        return AssistantResponse(
            response_text=response_text,
            mode=mode,
            confidence=confidence,
            audio_file=None
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Voice upload processing error: {e}")
        raise HTTPException(status_code=500, detail=f"Voice processing failed: {str(e)}")

@app.get("/api/reminders")
async def get_reminders():
    """Get all upcoming reminders (not completed) from SQLite"""
    try:
        from datetime import datetime, timedelta
        
        # Get reminders from SQLite database - wrap in try/except
        try:
            due_reminders = reminder_manager.get_due_reminders()
            today_reminders = reminder_manager.get_today_reminders()
        except Exception as db_error:
            print(f"Database error getting reminders: {db_error}")
            return {"reminders": []}
        
        # Combine and format
        all_reminders = []
        seen_ids = set()
        
        # Add today's reminders
        try:
            for reminder in today_reminders:
                if reminder['id'] not in seen_ids:
                    all_reminders.append({
                        "id": reminder['id'],
                        "description": reminder['text'],
                        "date": reminder['remind_time'].strftime("%Y-%m-%d"),
                        "time": reminder['remind_time'].strftime("%H:%M"),
                        "remind_time": reminder['remind_time'].isoformat()
                    })
                    seen_ids.add(reminder['id'])
        except Exception as e:
            print(f"Error formatting today's reminders: {e}")
        
        # Get upcoming reminders (next 30 days)
        try:
            import sqlite3
            from pathlib import Path
            DB_DIR = Path(__file__).parent.parent / "data"
            DB_PATH = DB_DIR / "reminders.db"
            
            try:
                conn = sqlite3.connect(str(DB_PATH))
                cursor = conn.cursor()
                
                today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                future_end = today_start + timedelta(days=30)
                
                cursor.execute("""
                    SELECT id, text, remind_time, status
                    FROM reminders
                    WHERE remind_time >= ? AND remind_time < ? AND status = 'pending'
                    ORDER BY remind_time ASC
                """, (today_start.isoformat(), future_end.isoformat()))
                
                rows = cursor.fetchall()
                conn.close()
                
                for row in rows:
                    if row[0] not in seen_ids:
                        remind_dt = datetime.fromisoformat(row[2])
                        all_reminders.append({
                            "id": row[0],
                            "description": row[1],
                            "date": remind_dt.strftime("%Y-%m-%d"),
                            "time": remind_dt.strftime("%H:%M"),
                            "remind_time": row[2]
                        })
                        seen_ids.add(row[0])
            except sqlite3.Error as db_error:
                print(f"Database error fetching upcoming reminders: {db_error}")
            except Exception as e:
                print(f"Error fetching upcoming reminders: {e}")
        except Exception as e:
            print(f"Error in reminders query: {e}")
        
        # Sort by date and time
        all_reminders.sort(key=lambda x: (x.get("date", ""), x.get("time", "")))
        
        return {"reminders": all_reminders}
    except Exception as e:
        print(f"Error getting reminders: {e}")
        import traceback
        traceback.print_exc()
        return {"reminders": []}

@app.get("/api/reminders/due")
async def get_due_reminders():
    """Get reminders that are due right now (for frontend polling)"""
    try:
        from datetime import datetime
        
        # Get due reminders from SQLite - wrap in try/except
        try:
            due_reminders = reminder_manager.get_due_reminders()
        except Exception as db_error:
            print(f"Database error getting due reminders: {db_error}")
            return {"reminders": []}
        
        # Format for frontend
        formatted = []
        try:
            for reminder in due_reminders:
                formatted.append({
                    "id": reminder['id'],
                    "text": reminder['text'],
                    "time": reminder['remind_time'].strftime("%I:%M %p"),
                    "remind_time": reminder['remind_time'].isoformat()
                })
        except Exception as e:
            print(f"Error formatting due reminders: {e}")
            return {"reminders": []}
        
        # Mark reminders as done after returning them (so they don't repeat)
        try:
            for reminder in due_reminders:
                reminder_manager.mark_done(reminder['id'])
        except Exception as e:
            print(f"Error marking reminders as done: {e}")
            # Continue - already formatted the response
        
        return {"reminders": formatted}
    except Exception as e:
        print(f"Error getting due reminders: {e}")
        import traceback
        traceback.print_exc()
        return {"reminders": []}

@app.get("/health")
async def health_check():
    """
    Health check endpoint with system status
    Production-ready health monitoring
    """
    health_status = {
        "status": "healthy",
        "service": "VARIX Backend",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "components": {}
    }
    
    # Check TTS
    try:
        tts_status = "ok" if tts_manager.engine else "unavailable"
        health_status["components"]["tts"] = tts_status
    except Exception as e:
        health_status["components"]["tts"] = f"error: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check database
    try:
        from utils.memory_db import get_memory_db
        db = get_memory_db()
        with db._get_connection() as conn:
            conn.execute("SELECT 1")
        health_status["components"]["database"] = "ok"
    except Exception as e:
        health_status["components"]["database"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"
    
    # Check session manager
    try:
        session_count = len(session_manager.sessions)
        health_status["components"]["sessions"] = f"ok ({session_count} active)"
    except Exception as e:
        health_status["components"]["sessions"] = f"error: {str(e)}"
    
    return health_status

# Serve assets static files (for API responses that may reference assets)
assets_dir = Path(__file__).parent.parent / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

# Serve frontend static files
if frontend_dir.exists():
    app.mount("/frontend", StaticFiles(directory=str(frontend_dir)), name="frontend")
    
    # Serve frontend/index.html at root route (must be defined after API routes)
    @app.get("/", response_class=FileResponse)
    async def root_page():
        """Serve frontend at root - VARIX chat interface"""
        try:
            index_file = frontend_dir / "index.html"
            if index_file.exists():
                return FileResponse(index_file)
            # Fallback to API info if frontend not found
            return {
                "service": "VARIX Backend API",
                "version": "1.0.0",
                "status": "running",
                "note": "Frontend files not found. API endpoints available at /api/*",
                "endpoints": {
                    "/api/process": "Process user input",
                    "/api/detect-mode": "Detect user intent mode",
                    "/api/voice": "Process voice input",
                    "/api/status": "Get system status",
                    "/api/reminders": "Get all reminders",
                    "/api/reminders/due": "Get due reminders",
                    "/health": "Health check",
                    "/docs": "Interactive API documentation"
                }
            }
        except Exception as e:
            logger.error("Error serving frontend page", error_category=ErrorCategory.SYSTEM, exc_info=e)
            raise HTTPException(status_code=500, detail=f"Error serving frontend: {str(e)}")
    
    @app.get("/avatar", response_class=FileResponse)
    async def avatar_page():
        """Serve frontend avatar page (alias for root)"""
        try:
            index_file = frontend_dir / "index.html"
            if index_file.exists():
                return FileResponse(index_file)
            raise HTTPException(status_code=404, detail="Frontend not found")
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Error serving avatar page", error_category=ErrorCategory.SYSTEM, exc_info=e)
            raise HTTPException(status_code=500, detail=f"Error serving frontend: {str(e)}")
else:
    # Frontend not found - provide API info at root
    @app.get("/")
    async def root():
        """Root endpoint - API information (frontend not available)"""
        return {
            "service": "VARIX Backend API",
            "version": "1.0.0",
            "status": "running",
            "note": "Frontend directory not found. API endpoints available.",
            "endpoints": {
                "/api/process": "Process user input",
                "/api/detect-mode": "Detect user intent mode",
                "/api/voice": "Process voice input",
                "/api/status": "Get system status",
                "/api/reminders": "Get all reminders",
                "/api/reminders/due": "Get due reminders",
                "/health": "Health check",
                "/docs": "Interactive API documentation"
            }
        }

# Serve backend output directory for audio files
output_dir = Path(__file__).parent / "output"
if output_dir.exists():
    app.mount("/backend/output", StaticFiles(directory=str(output_dir)), name="backend_output")

if __name__ == "__main__":
    import uvicorn
    print("🚀 VARIX Backend Starting on http://localhost:8000")
    print("📡 Open http://localhost:8000 in your browser")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000)

