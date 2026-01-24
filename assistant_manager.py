"""
VARIX Assistant Manager - Routes requests to appropriate mode handlers
"""

import sys
import threading
from pathlib import Path

# Add modes to path
sys.path.insert(0, str(Path(__file__).parent / "modes"))

from modes.general import GeneralMode
from modes.doctor import DoctorMode
from modes.fitness import FitnessMode
from modes.journal import JournalMode
from voice_output import get_tts_manager
from mode_detector import detect_mode

class AssistantManager:
    """
    Routes user requests to the appropriate mode handler
    Manages all AI modes seamlessly
    """
    
    def __init__(self):
        """Initialize all mode handlers with error handling"""
        self.modes = {}
        self.unavailable_modes = set()  # Track modes that failed to initialize
        
        # Initialize each mode handler with error handling
        mode_classes = {
            "general": GeneralMode,
            "doctor": DoctorMode,
            "fitness": FitnessMode,
            "journal": JournalMode,
        }
        
        for mode_name, mode_class in mode_classes.items():
            try:
                self.modes[mode_name] = mode_class()
            except Exception as e:
                print(f"ERROR: Failed to initialize {mode_name} mode: {e}")
                import traceback
                traceback.print_exc()
                self.unavailable_modes.add(mode_name)
        
        # Ensure at least general mode is available (it should always work)
        if "general" not in self.modes:
            print("CRITICAL ERROR: General mode failed to initialize. VARIX cannot start.")
            raise RuntimeError("General mode initialization failed - VARIX cannot start without it")
        
        self.current_mode = "general"
        self._mode_lock = threading.Lock()  # Thread-safe lock for current_mode
        self.voice_out = get_tts_manager()  # Use global TTS instance
        
        # Log initialization status
        if self.unavailable_modes:
            print(f"WARNING: The following modes are unavailable: {', '.join(self.unavailable_modes)}")
            print(f"INFO: Available modes: {', '.join(self.modes.keys())}")
        else:
            print("INFO: All modes initialized successfully")
    
    def handle_request(self, user_input: str, mode: str, frontend_mode_hint: str | None = None) -> str:
        """
        Route request to appropriate mode handler
        
        Args:
            user_input: User's text input
            mode: Detected mode (general, doctor, fitness, journal)
            frontend_mode_hint: Optional frontend mode hint ("auto", "note", "journal", "memory")
            
        Returns:
            Response text from the mode handler
        """
        try:
            # Check if requested mode is available, fallback to general if not
            if mode not in self.modes:
                if mode in self.unavailable_modes:
                    print(f"WARNING: Requested mode '{mode}' is unavailable (failed during initialization). Using 'general' mode.")
                else:
                    print(f"WARNING: Unknown mode '{mode}'. Using 'general' mode.")
                mode = "general"
            
            # Thread-safe mode update
            with self._mode_lock:
                self.current_mode = mode
            
            handler = self.modes[mode]
            
            # Frontend mode hint is passed but not used to override voice commands
            # It's available for handlers to use as guidance for memory storage
            # For now, we just process normally - voice commands always win
            response = handler.process(user_input)
            return response
        
        except Exception as e:
            print(f"ERROR: Handler error in {mode}: {e}")
            import traceback
            traceback.print_exc()
            return "I encountered an issue. Please try again."
    
    def get_current_mode(self) -> str:
        """Get last used mode (thread-safe)"""
        with self._mode_lock:
            return self.current_mode
    
    def process(self, user_input: str) -> dict:
        """
        Process user input: detect mode and generate response
        
        Args:
            user_input: User's text input
            
        Returns:
            dict with "mode", "response", and "confidence"
        """
        # Detect mode
        mode_result = detect_mode(user_input)
        mode = mode_result["mode"]
        confidence = mode_result["confidence"]
        
        # Get response from appropriate handler
        response = self.handle_request(user_input, mode)
        
        return {
            "mode": mode,
            "response": response,
            "confidence": confidence
        }
    
    def speak_response(self, text: str, mode: str = "general"):
        """
        Speak the response using TTS
        
        Args:
            text: Text to speak
            mode: Mode for voice tone selection
        """
        if self.voice_out:
            self.voice_out.speak(text, mode)

