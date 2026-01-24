"""
VARIX Voice Output (Text-to-Speech)
Uses pyttsx3 for offline TTS with mode-specific voice tones
Includes queue-based speech to prevent overlapping
"""

import queue
import threading
from typing import Optional
from utils.logging_system import get_logger, ErrorCategory

try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False
    print("⚠️  pyttsx3 not available. Install with: pip install pyttsx3")

# Voice tone configuration for each mode
VOICE_TONES = {
    "general": {
        "rate": 150,      # Words per minute
        "volume": 0.9,    # 0.0 - 1.0
        "description": "Professional, neutral"
    },
    "doctor": {
        "rate": 140,      # Slower, more authoritative
        "volume": 0.85,
        "description": "Calm, medical"
    },
    "fitness": {
        "rate": 160,      # Energetic, fast-paced
        "volume": 0.95,
        "description": "Motivational, energetic"
    },
    "journal": {
        "rate": 130,      # Slower, empathetic
        "volume": 0.8,
        "description": "Warm, empathetic, friendly"
    }
}

class TTSManager:
    """
    Manages text-to-speech conversion with production features:
    - Bounded queue with backpressure
    - Multi-worker processing
    - Queue overflow protection
    - Performance monitoring
    - Mode-specific voice tones
    - Graceful fallback if TTS fails
    """

    def __init__(self, max_queue_size: int = 50, num_workers: int = 2):
        self.engine = None
        self.speech_queue = queue.Queue(maxsize=max_queue_size)
        self.is_speaking = False
        self.is_running = True
        self.speech_threads = []
        self.max_queue_size = max_queue_size
        self.num_workers = num_workers
        self.logger = get_logger("tts_manager")
        self.queue_drops = 0  # Track queue overflow events
        self._speaking_lock = threading.Lock()  # Thread-safe lock for is_speaking flag
        
        # Initialize TTS engine
        if TTS_AVAILABLE:
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty("rate", 150)
                self.engine.setProperty("volume", 0.9)
                # Use ASCII-safe print for Windows compatibility
                try:
                    print("✓ pyttsx3 TTS initialized")
                except UnicodeEncodeError:
                    print("pyttsx3 TTS initialized")
                
                # Start background speech workers
                self._start_speech_workers()
            except Exception as e:
                # Use ASCII-safe print for Windows compatibility
                try:
                    print(f"⚠️  pyttsx3 initialization failed: {e}")
                except UnicodeEncodeError:
                    print(f"WARNING: pyttsx3 initialization failed: {e}")
                self.engine = None
        else:
            # Use ASCII-safe print for Windows compatibility
            try:
                print("⚠️  Text-to-speech unavailable")
            except UnicodeEncodeError:
                print("WARNING: Text-to-speech unavailable")
    
    def _start_speech_workers(self):
        """Start multiple background worker threads for queue processing"""
        def speech_worker(worker_id: int):
            """Worker thread for processing speech queue"""
            while self.is_running:
                try:
                    text, mode = self.speech_queue.get(timeout=1)
                    if text:
                        self._speak_internal(text, mode)
                    self.speech_queue.task_done()
                except queue.Empty:
                    continue
                except Exception as e:
                    self.logger.warning(
                        f"Speech worker {worker_id} error",
                        error_category=ErrorCategory.VOICE,
                        exc_info=e
                    )
        
        try:
            for i in range(self.num_workers):
                worker = threading.Thread(
                    target=speech_worker,
                    args=(i,),
                    daemon=True,
                    name=f"TTSWorker-{i}"
                )
                worker.start()
                self.speech_threads.append(worker)
            self.logger.info(f"Started {self.num_workers} TTS worker threads")
        except Exception as e:
            self.logger.error(
                "Failed to start speech workers",
                error_category=ErrorCategory.VOICE,
                exc_info=e
            )
            # Continue without workers - TTS will be unavailable
    
    def _set_voice_tone(self, mode: str):
        """Set voice properties based on mode"""
        if not self.engine:
            return
        
        try:
            tone = VOICE_TONES.get(mode, VOICE_TONES["general"])
            self.engine.setProperty("rate", tone["rate"])
            self.engine.setProperty("volume", tone["volume"])
            
            # Try to select appropriate voice
            voices = self.engine.getProperty("voices")
            if voices:
                # Use female voice for journal mode if available
                voice_idx = 1 if mode == "journal" and len(voices) > 1 else 0
                self.engine.setProperty("voice", voices[voice_idx].id)
        except Exception as e:
            print(f"⚠️  Voice tone setting failed: {e}")
    
    def _speak_internal(self, text: str, mode: str):
        """Internal synchronous speak (runs in background thread)"""
        if not self.engine or not text:
            return
        
        # Thread-safe flag update
        with self._speaking_lock:
            self.is_speaking = True
        
        try:
            self._set_voice_tone(mode)
            self.engine.say(text)
            self.engine.runAndWait()
            self.logger.debug(f"Spoke [{mode}]: {text[:50]}...")
        except Exception as e:
            self.logger.warning(
                "TTS error (text-only fallback)",
                error_category=ErrorCategory.VOICE,
                exc_info=e
            )
        finally:
            # Thread-safe flag update
            with self._speaking_lock:
                self.is_speaking = False
    
    def speak(self, text: str, mode: str = "general") -> bool:
        """
        Queue text for speech (non-blocking)
        
        Args:
            text: Text to speak
            mode: Mode name for voice tone selection
            
        Returns:
            True if queued successfully, False otherwise
        """
        if not text or not text.strip():
            return False
        
        if not self.engine:
            print(f"📝 {text[:50]}... (TTS unavailable)")
            return False
        
        try:
            self.speech_queue.put_nowait((text.strip(), mode))
            return True
        except queue.Full:
            self.queue_drops += 1
            self.logger.warning(
                f"Speech queue full (size: {self.speech_queue.qsize()}), dropping message",
                error_category=ErrorCategory.VOICE
            )
            # Try to clear old items if queue is consistently full
            if self.queue_drops % 10 == 0:
                try:
                    # Remove oldest item to make room
                    self.speech_queue.get_nowait()
                    self.speech_queue.put_nowait((text.strip(), mode))
                    self.logger.info("Cleared queue backlog, queued new message")
                    return True
                except queue.Empty:
                    pass
            return False
        except Exception as e:
            self.logger.error(
                "Queue error",
                error_category=ErrorCategory.VOICE,
                exc_info=e
            )
            return False
    
    def stop(self):
        """Stop current speech playback"""
        try:
            if self.engine:
                self.engine.stop()
            self.is_speaking = False
            print("⏹️  Speech stopped")
        except Exception as e:
            print(f"⚠️  Stop error: {e}")
    
    def wait_until_done(self):
        """Wait for all queued speech to complete"""
        try:
            self.speech_queue.join()
        except Exception as e:
            print(f"⚠️  Wait error: {e}")
    
    def cleanup(self):
        """Clean up TTS resources"""
        self.is_running = False
        
        # Wait for all workers to finish
        for thread in self.speech_threads:
            try:
                thread.join(timeout=2)
            except Exception:
                pass
        
        # Wait for queue to drain
        try:
            self.speech_queue.join()
        except Exception:
            pass
        
        if self.engine:
            try:
                self.engine.stop()
            except Exception:
                pass
        
        self.logger.info("TTS cleaned up")


# Global TTS manager instance
_tts_manager = None

def init_tts() -> TTSManager:
    """Initialize global TTS manager"""
    global _tts_manager
    _tts_manager = TTSManager()
    return _tts_manager

def speak_text(text: str, mode: str = "general") -> bool:
    """
    Speak text using global TTS manager
    
    This function never raises exceptions - failures are logged and ignored.
    
    Args:
        text: Text to speak
        mode: Mode name for voice tone selection
        
    Returns:
        True if speech was queued successfully, False otherwise
    """
    global _tts_manager
    try:
        if _tts_manager is None:
            _tts_manager = TTSManager()
        return _tts_manager.speak(text, mode)
    except Exception as e:
        # Log error but never crash - TTS is optional
        print(f"[WARNING] speak_text() failed: {e}")
        return False

def get_tts_manager() -> TTSManager:
    """Get global TTS manager"""
    global _tts_manager
    try:
        if _tts_manager is None:
            _tts_manager = TTSManager()
        return _tts_manager
    except Exception as e:
        # If initialization fails, return a minimal TTSManager with no engine
        print(f"[WARNING] Failed to initialize TTS manager: {e}")
        # Create a minimal manager that won't crash
        _tts_manager = TTSManager.__new__(TTSManager)
        _tts_manager.engine = None
        _tts_manager.speech_queue = queue.Queue(maxsize=50)
        _tts_manager.is_speaking = False
        _tts_manager.is_running = False
        _tts_manager.speech_thread = None
        return _tts_manager
