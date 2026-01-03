"""
VARIX Backend Server - FastAPI Application
Multi-mode AI Assistant with Intent Detection
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from assistant_manager import AssistantManager
from mode_detector import detect_mode
from voice_output import get_tts_manager
from voice_input import transcribe_audio_file
import tempfile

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

@app.get("/")
async def root():
    """Root endpoint - API information (frontend disabled for testing)"""
    return {
        "service": "VARIX Backend API",
        "version": "1.0.0",
        "status": "running",
        "note": "Frontend disabled - testing backend features only",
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
            "/health": "Health check"
        }
    }

@app.post("/api/detect-mode", response_model=ModeDetectionResponse)
async def detect_user_mode(input_data: UserInput):
    """
    Detect the appropriate mode for user input
    
    Layer 1: Keyword-based detection (fast)
    Layer 2: LLM-based detection (fallback, accurate)
    """
    try:
        mode_result = detect_mode(input_data.text)
        return ModeDetectionResponse(
            mode=mode_result["mode"],
            confidence=mode_result["confidence"]
        )
    except Exception as e:
        print(f"Mode detection error: {e}")
        raise HTTPException(status_code=500, detail=f"Mode detection failed: {str(e)}")

@app.post("/api/process", response_model=AssistantResponse)
async def process_user_input(input_data: UserInput):
    """
    Main endpoint: Detect mode → Route to handler → Generate response → Speak
    """
    try:
        # Input validation
        if not input_data.text or not input_data.text.strip():
            return AssistantResponse(
                response_text="Please provide a valid input.",
                mode="general",
                confidence=0.0,
                audio_file=None
            )
        
        # Step 1: Detect mode
        mode_result = detect_mode(input_data.text)
        mode = mode_result["mode"]
        confidence = mode_result["confidence"]
        
        # Step 2: Route to appropriate mode handler
        response_text = assistant_manager.handle_request(input_data.text, mode)
        
        # Step 3: Generate speech (non-blocking, queue-based)
        audio_file = None
        try:
            tts_manager.speak(response_text, mode)
        except Exception as tts_error:
            print(f"[WARNING] TTS error (non-critical): {tts_error}")
            # Continue without TTS - response still returned
        
        return AssistantResponse(
            response_text=response_text,
            mode=mode,
            confidence=confidence,
            audio_file=audio_file
        )
    
    except Exception as e:
        print(f"Processing error: {e}")
        import traceback
        traceback.print_exc()
        # Return friendly error instead of raising exception
        return AssistantResponse(
            response_text=f"I encountered an issue processing that. Please try again or rephrase your request.",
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
async def process_voice_upload(file: UploadFile = File(...)):
    """Accept an uploaded audio file (wav) and transcribe it, then process like text input"""
    try:
        # Save uploaded file to a temp file
        suffix = Path(file.filename).suffix or ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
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
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "VARIX Backend",
        "version": "1.0.0"
    }

# Serve assets static files (for API responses that may reference assets)
assets_dir = Path(__file__).parent.parent / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

# Serve frontend static files - DISABLED FOR TESTING
# if frontend_dir.exists():
#     app.mount("/frontend", StaticFiles(directory=str(frontend_dir)), name="frontend")
#     # Serve frontend/index.html at /avatar route
#     @app.get("/avatar")
#     async def avatar_page():
#         try:
#             index_file = frontend_dir / "index.html"
#             if index_file.exists():
#                 return FileResponse(index_file)
#             raise HTTPException(status_code=404, detail="Frontend not found")
#         except HTTPException:
#             raise
#         except Exception as e:
#             print(f"Error serving avatar page: {e}")
#             raise HTTPException(status_code=500, detail=f"Error serving frontend: {str(e)}")

# Serve backend output directory for audio files
output_dir = Path(__file__).parent / "output"
if output_dir.exists():
    app.mount("/backend/output", StaticFiles(directory=str(output_dir)), name="backend_output")

if __name__ == "__main__":
    import uvicorn
    print("🚀 VARIX Backend Starting on http://localhost:8000")
    print("📡 Open http://localhost:8000 in your browser")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000)

