"""
VARIX Voice Input (Speech-to-Text)
Offline Vosk with fallback to Google Speech Recognition
"""

import json
import queue
import threading
from typing import Optional
import sys
from pathlib import Path
from utils.logging_system import get_logger, ErrorCategory

# Helper function for Windows-safe printing
def safe_print(text):
    """Print text with Windows encoding fallback"""
    try:
        print(text)
    except UnicodeEncodeError:
        # Replace common Unicode characters with ASCII equivalents
        text_ascii = text.replace("⚠️", "WARNING:").replace("✓", "[OK]").replace("❌", "ERROR:").replace("🎤", "[MIC]")
        print(text_ascii)

# Try importing Vosk (offline STT)
try:
    import pyaudio
    from vosk import Model, KaldiRecognizer
    VOSK_AVAILABLE = True
except ImportError:
    VOSK_AVAILABLE = False
    safe_print("WARNING: Vosk not available. Will use SpeechRecognition with Google API.")

# Fallback to SpeechRecognition
try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False
    safe_print("WARNING: speech_recognition not available. Install with: pip install SpeechRecognition")

class STTManager:
    """
    Manages speech-to-text conversion with production features:
    - Audio device auto-detection
    - Mic disconnect handling
    - Automatic recovery
    - Performance monitoring
    Priority: Vosk (offline) → SpeechRecognition + Google API (online)
    """
    
    def __init__(self, model_path: str = None):
        self.recognizer_type = None
        self.model = None
        self.is_listening = False
        self.recognized_text = ""
        self.logger = get_logger("stt_manager")
        self.device_available = True
        self.consecutive_failures = 0
        self.max_consecutive_failures = 3
        
        # Try to initialize Vosk
        if VOSK_AVAILABLE:
            try:
                # Look for model in standard locations
                if model_path is None:
                    # Try common model locations
                    possible_paths = [
                        Path("vosk-model-small-en-us-0.15"),
                        Path("../vosk-model-small-en-us-0.15"),
                        Path("vosk-model-small-en-us-0.15 (1)/vosk-model-small-en-us-0.15"),
                        Path("vosk-model-small-en-us-0.15 (1)")
                    ]
                    
                    for p in possible_paths:
                        if p.exists():
                            model_path = str(p)
                            break
                
                if model_path and Path(model_path).exists():
                    self.model = Model(model_path)
                    self.recognizer_type = "vosk"
                    try:
                        print("✓ Vosk STT initialized (offline)")
                    except UnicodeEncodeError:
                        print("Vosk STT initialized (offline)")
                else:
                    try:
                        print(f"WARNING: Vosk model not found at {model_path}")
                    except UnicodeEncodeError:
                        print(f"WARNING: Vosk model not found at {model_path}")
                    self.recognizer_type = None
            except Exception as e:
                try:
                    print(f"WARNING: Vosk initialization failed: {e}")
                except UnicodeEncodeError:
                    print(f"WARNING: Vosk initialization failed: {e}")
        
        # Fallback to SpeechRecognition
        if not self.recognizer_type and SR_AVAILABLE:
            try:
                self.recognizer = sr.Recognizer()
                self.recognizer_type = "speech_recognition"
                safe_print("[OK] Speech Recognition initialized (uses Google API)")
            except Exception as e:
                safe_print(f"WARNING: Speech Recognition initialization failed: {e}")
        
        if not self.recognizer_type:
            safe_print("ERROR: No STT system available. Install Vosk or SpeechRecognition.")
    
    def listen_vosk(self) -> Optional[str]:
        """
        Listen using Vosk (offline)
        More reliable for local deployment
        """
        if not VOSK_AVAILABLE:
            return None
            
        try:
            import pyaudio
            import time
            
            # Initialize PyAudio with error handling
            try:
                p = pyaudio.PyAudio()
                # Auto-detect audio devices
                device_count = p.get_device_count()
                input_devices = []
                for i in range(device_count):
                    try:
                        info = p.get_device_info_by_index(i)
                        if info['maxInputChannels'] > 0:
                            input_devices.append((i, info['name']))
                    except:
                        pass
                
                if not input_devices:
                    self.logger.warning("No audio input devices detected", error_category=ErrorCategory.VOICE)
                    self.device_available = False
                    p.terminate()
                    return None
                
                self.device_available = True
                self.logger.info(f"Found {len(input_devices)} audio input device(s)")
                
            except OSError as e:
                self.logger.error(
                    "No audio input device available",
                    error_category=ErrorCategory.VOICE,
                    exc_info=e
                )
                self.device_available = False
                return None
            except Exception as e:
                self.logger.error(
                    "Failed to initialize PyAudio",
                    error_category=ErrorCategory.VOICE,
                    exc_info=e
                )
                self.device_available = False
                return None
            
            # Open audio stream with error handling
            try:
                stream = p.open(
                    format=pyaudio.paFloat32,
                    channels=1,
                    rate=16000,
                    input=True,
                    frames_per_buffer=4096
                )
            except OSError as e:
                self.logger.error(
                    "Cannot open audio stream (device may be in use or unavailable)",
                    error_category=ErrorCategory.VOICE,
                    exc_info=e
                )
                self.device_available = False
                self.consecutive_failures += 1
                p.terminate()
                return None
            except Exception as e:
                self.logger.error(
                    "Failed to open audio stream",
                    error_category=ErrorCategory.VOICE,
                    exc_info=e
                )
                self.consecutive_failures += 1
                p.terminate()
                return None
            
            rec = KaldiRecognizer(self.model, 16000)
            rec.SetWords(json.dumps(["what", "time", "weather", "fever", "workout"]))
            
            safe_print("[MIC] Listening (Vosk)...")
            self.is_listening = True
            
            start_time = time.time()
            timeout = 10  # 10 second timeout
            
            while self.is_listening:
                # Check timeout
                if time.time() - start_time > timeout:
                    safe_print("[TIMEOUT] No speech detected within timeout period")
                    break
                    
                data = stream.read(4096, exception_on_overflow=False)
                if len(data) == 0:
                    break
                
                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    if result.get("text"):
                        text = result["text"]
                        self.recognized_text = text
                        self.consecutive_failures = 0  # Reset on success
                        stream.stop_stream()
                        stream.close()
                        p.terminate()
                        self.logger.info(f"Recognized: {text[:50]}...")
                        return text
            
            # Final result
            final_result = json.loads(rec.FinalResult())
            text = final_result.get("text", "")
            
            stream.stop_stream()
            stream.close()
            p.terminate()
            
            if text:
                self.recognized_text = text
                self.consecutive_failures = 0  # Reset on success
                self.logger.info(f"Recognized: {text[:50]}...")
                return text
            
            self.consecutive_failures += 1
            if self.consecutive_failures >= self.max_consecutive_failures:
                self.logger.warning(
                    f"Multiple consecutive STT failures ({self.consecutive_failures})",
                    error_category=ErrorCategory.VOICE
                )
            
            return None
            
        except Exception as e:
            self.consecutive_failures += 1
            self.logger.error(
                "Vosk listening error",
                error_category=ErrorCategory.VOICE,
                exc_info=e
            )
            return None
    
    def listen_google(self) -> Optional[str]:
        """
        Listen using Google Speech Recognition (online)
        Fallback when Vosk is unavailable
        """
        if not SR_AVAILABLE:
            safe_print("ERROR: SpeechRecognition not installed")
            return None
        
        try:
            # Try to initialize microphone with error handling
            try:
                source = sr.Microphone()
            except OSError as e:
                safe_print(f"ERROR: No audio input device available: {e}")
                return None
            except Exception as e:
                safe_print(f"ERROR: Failed to initialize microphone: {e}")
                return None
            
            with source:
                safe_print("[MIC] Listening (Google STT)...")
                self.is_listening = True
                
                # Adjust for ambient noise with error handling
                try:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                except OSError as e:
                    safe_print(f"ERROR: Audio device unavailable during noise adjustment: {e}")
                    self.is_listening = False
                    return None
                
                try:
                    audio = self.recognizer.listen(source, timeout=10, phrase_time_limit=10)
                except OSError as e:
                    safe_print(f"ERROR: Audio device unavailable during listening: {e}")
                    self.is_listening = False
                    return None
                
                self.is_listening = False
                
                try:
                    text = self.recognizer.recognize_google(audio)
                    self.recognized_text = text
                    safe_print(f"[OK] Recognized: {text}")
                    return text
                except sr.UnknownValueError:
                    safe_print("WARNING: Could not understand audio")
                    return None
                except sr.RequestError as e:
                    safe_print(f"WARNING: Google API error: {e}")
                    return None
        
        except Exception as e:
            safe_print(f"ERROR: Google listening error: {e}")
            return None
    
    def listen(self) -> Optional[str]:
        """
        Main listening function
        Automatically uses best available STT
        """
        if not self.recognizer_type:
            safe_print("ERROR: No STT system available")
            return None
        
        if self.recognizer_type == "vosk":
            return self.listen_vosk()
        elif self.recognizer_type == "speech_recognition":
            return self.listen_google()
        
        return None
    
    def stop(self):
        """Stop listening"""
        self.is_listening = False
        print("⏹️  Listening stopped")
    
    def get_last_recognized(self) -> str:
        """Get the last recognized text"""
        return self.recognized_text


# Global STT manager instance
_stt_manager = None

def init_stt(model_path: str = None) -> STTManager:
    """Initialize global STT manager"""
    global _stt_manager
    _stt_manager = STTManager(model_path)
    return _stt_manager

def listen_for_speech() -> Optional[str]:
    """Listen for speech and return text"""
    global _stt_manager
    if _stt_manager is None:
        _stt_manager = STTManager()
    return _stt_manager.listen()

def get_stt_manager() -> STTManager:
    """Get global STT manager"""
    global _stt_manager
    if _stt_manager is None:
        _stt_manager = STTManager()
    return _stt_manager


def transcribe_audio_file(file_path: str) -> Optional[str]:
    """
    Transcribe a WAV/PCM audio file using Vosk if available,
    otherwise fallback to SpeechRecognition (Google) if installed.
    Returns recognized text or None.
    """
    # Try Vosk first
    if VOSK_AVAILABLE:
        try:
            import wave
            from vosk import Model, KaldiRecognizer
            
            wf = wave.open(file_path, "rb")
            if wf.getnchannels() not in (1, 2):
                # Vosk prefers mono, but try anyway
                pass

            # Use global STT manager's model, or try to find one
            model = _stt_manager.model if _stt_manager and _stt_manager.model else None
            if not model:
                # Try to find model path
                possible_paths = [
                    Path("vosk-model-small-en-us-0.15"),
                    Path("vosk-model-small-en-us-0.15 (1)/vosk-model-small-en-us-0.15"),
                    Path("vosk-model-small-en-us-0.15 (1)")
                ]
                for p in possible_paths:
                    if p.exists():
                        model = Model(str(p))
                        break
            
            if not model:
                safe_print("WARNING: Vosk model not found")
                raise Exception("Model not found")

            rec = KaldiRecognizer(model, wf.getframerate())
            rec.SetWords(True)

            results = []
            while True:
                data = wf.readframes(4000)
                if len(data) == 0:
                    break
                if rec.AcceptWaveform(data):
                    part = json.loads(rec.Result())
                    if part.get("text"):
                        results.append(part["text"])

            final = json.loads(rec.FinalResult())
            if final.get("text"):
                results.append(final["text"])

            wf.close()
            text = ' '.join(results).strip()
            return text if text else None
        except Exception as e:
            safe_print(f"WARNING: Vosk file transcription failed: {e}")

    # Fallback to SpeechRecognition
    if SR_AVAILABLE:
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            with sr.AudioFile(file_path) as source:
                audio = r.record(source)
            try:
                text = r.recognize_google(audio)
                return text
            except sr.UnknownValueError:
                return None
            except sr.RequestError as e:
                safe_print(f"WARNING: Google Speech API error during file transcription: {e}")
                return None
        except Exception as e:
            safe_print(f"WARNING: SpeechRecognition file transcription failed: {e}")

    safe_print("ERROR: No suitable transcription method available for uploaded audio")
    return None


class VoiceInput:
    """
    Wrapper class for voice input that matches GUI expectations
    Provides a simple interface for listening to speech
    """
    
    def __init__(self):
        """Initialize voice input with STT manager"""
        self.stt_manager = STTManager()
        self.available = self.stt_manager.recognizer_type is not None
    
    def listen(self, timeout: int = 5, phrase_time_limit: int = 12) -> Optional[str]:
        """
        Listen for speech input
        
        Args:
            timeout: Maximum time to wait for speech (seconds)
            phrase_time_limit: Maximum length of phrase (seconds)
            
        Returns:
            Recognized text or None
        """
        if not self.available:
            return None
        
        if self.stt_manager.recognizer_type == "vosk":
            return self.stt_manager.listen_vosk()
        elif self.stt_manager.recognizer_type == "speech_recognition" and SR_AVAILABLE:
            try:
                import speech_recognition as sr
                recognizer = self.stt_manager.recognizer
                with sr.Microphone() as source:
                    recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = recognizer.listen(
                        source, 
                        timeout=timeout, 
                        phrase_time_limit=phrase_time_limit
                    )
                    text = recognizer.recognize_google(audio)
                    return text
            except sr.UnknownValueError:
                return None
            except sr.RequestError:
                return None
            except Exception:
                return None
        
        return None
    
    def cleanup(self):
        """Clean up voice input resources"""
        if hasattr(self.stt_manager, 'stop'):
            self.stt_manager.stop()