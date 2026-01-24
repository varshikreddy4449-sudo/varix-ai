"""
VARIX Core - Voice-First Personal Assistant
Main entry point for voice-based interaction
"""

import sys
import time
import traceback
import threading
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from voice_input import init_stt, get_stt_manager
from voice_output import init_tts, get_tts_manager, speak_text
from assistant_manager import AssistantManager
from mode_detector import detect_mode
from core.reminder_manager import get_reminder_manager
from utils.context_engine import get_context_engine
from utils.assistant_memory import get_memory
from utils.memory_db import get_memory_db
from utils.rule_decay import apply_rule_decay

# Install global exception hooks to capture thread errors
def _threading_exception_hook(args):
    print("Unhandled exception in thread:\n", flush=True)
    traceback.print_exception(args.exc_type, args.exc_value, args.exc_traceback)

def _global_excepthook(exc_type, exc_value, exc_tb):
    print("Unhandled exception:\n", flush=True)
    traceback.print_exception(exc_type, exc_value, exc_tb)

threading.excepthook = _threading_exception_hook
sys.excepthook = _global_excepthook


class VarixCore:
    """
    Core VARIX assistant - voice-first, backend-driven
    Implements wake-word listening and command processing
    """
    
    def __init__(self):
        """Initialize VARIX core components"""
        print("=" * 60)
        print("VARIX - Voice-First Personal Assistant")
        print("=" * 60)
        print("\nInitializing components...")
        
        # Initialize STT (once)
        self.stt_manager = init_stt()
        if not self.stt_manager.recognizer_type:
            print("WARNING: STT not available. Voice input may not work.")
        
        # Initialize TTS (once)
        self.tts_manager = init_tts()
        
        # Initialize Assistant Manager
        self.assistant = AssistantManager()
        
        # Initialize Reminder Manager
        self.reminder_manager = get_reminder_manager()
        
        # Initialize Context Engine
        self.context_engine = get_context_engine()
        
        # Initialize Memory
        self.memory = get_memory()
        
        # Initialize Database (ensures tables are created on startup)
        self.memory_db = get_memory_db()
        
        print("\nVARIX ready. Say 'hey varix' to activate.")
        print("Or speak directly to give a command.\n")
    def cleanup(self):
        """Clean up resources on shutdown"""
        print("\n[SHUTDOWN] Cleaning up VARIX resources...")
        
        # Stop STT
        try:
            if self.stt_manager:
                self.stt_manager.stop()
                print("[SHUTDOWN] STT stopped")
        except Exception as e:
            print(f"[SHUTDOWN] Error stopping STT: {e}")
        
        # Stop TTS
        try:
            if self.tts_manager:
                self.tts_manager.cleanup()
                print("[SHUTDOWN] TTS cleaned up")
        except Exception as e:
            print(f"[SHUTDOWN] Error cleaning up TTS: {e}")
        
        # Stop reminder scheduler (if running in backend)
        try:
            from core.reminder_scheduler import get_scheduler
            scheduler = get_scheduler()
            if scheduler and scheduler.is_running:
                scheduler.stop()
                print("[SHUTDOWN] Reminder scheduler stopped")
        except Exception as e:
            print(f"[SHUTDOWN] Error stopping scheduler: {e}")
        
        print("[SHUTDOWN] Cleanup complete")

    def detect_wake_word(self, text: str) -> bool:
        """
        Detect wake word in text
        
        Args:
            text: Recognized text
            
        Returns:
            True if wake word detected
        """
        if not text:
            return False
        
        text_lower = text.lower().strip()
        wake_phrases = ["hey varix", "hey varix", "varix", "hey varix"]
        
        return any(phrase in text_lower for phrase in wake_phrases)
    
    def normalize_text(self, text: str) -> str:
        """
        Normalize recognized text
        
        Args:
            text: Raw recognized text
            
        Returns:
            Normalized text
        """
        if not text:
            return ""
        
        # Remove wake word if present
        text_lower = text.lower()
        for phrase in ["hey varix", "hey varix"]:
            if phrase in text_lower:
                text = text.replace(phrase, "").strip()
        
        return text.strip()
    
    def process_command_with_mode(self, user_input: str) -> tuple[str, str]:
        """
        Process user command and return both response and mode
        Avoids duplicate detect_mode calls in the main loop
        
        Args:
            user_input: User's command text
            
        Returns:
            Tuple of (response_text, mode)
        """
        if not user_input or not user_input.strip():
            return "", "general"
        
        try:
            # Step 1: Detect mode
            mode_result = detect_mode(user_input)
            mode = mode_result["mode"]
            
            # Step 2: Get context-aware response
            response = self.assistant.handle_request(user_input, mode)
            
            return response, mode
            
        except Exception as e:
            print(f"Error processing command: {e}")
            return "I encountered an issue. Please try again.", "general"
    
    def run(self):
        """
        Main loop: Wake word → Listen → Process → Speak → Repeat
        """
        print("Starting VARIX voice loop...\n")
        
        wake_word_detected = False
        command_count = 0
        DECAY_CHECK_INTERVAL = 100  # Apply decay every 100 commands (performance optimization)
        
        consecutive_failures = 0
        MAX_CONSECUTIVE_FAILURES = 5  # Prevent infinite retry loops
        
        while True:
            try:
                # Listen for speech
                print("Listening...")
                
                # Handle STT failure gracefully
                if not self.stt_manager or not self.stt_manager.recognizer_type:
                    print("[WARNING] STT not available. Waiting for recovery...")
                    time.sleep(5)
                    # Attempt ONE reinitialization
                    if consecutive_failures == 0:
                        try:
                            self.stt_manager = init_stt()
                            if self.stt_manager.recognizer_type:
                                print("[RECOVERY] STT reinitialized successfully")
                                consecutive_failures = 0
                            else:
                                consecutive_failures += 1
                        except Exception as e:
                            print(f"[ERROR] STT reinitialization failed: {e}")
                            consecutive_failures += 1
                    
                    if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                        print("[ERROR] STT failed multiple times. Exiting cleanly.")
                        self.cleanup()
                        break
                    continue
                
                recognized_text = self.stt_manager.listen()
                
                # Only reset failures on meaningful recognition
                # Empty recognition is still a failure case
                if recognized_text and recognized_text.strip():
                    consecutive_failures = 0  # Reset on successful recognition
                elif consecutive_failures > 0:
                    # Don't reset to 0, but don't increment either for empty recognition
                    # This allows recovery attempts while tracking persistent failures
                    pass
                # If consecutive_failures is 0 and we get empty, it stays 0 (first failure)
                
                print(f"Recognized: {recognized_text}")
                
                # Check for wake word
                if self.detect_wake_word(recognized_text):
                    wake_word_detected = True
                    speak_text("Yes, how can I help?", "general")
                    print("Wake word detected. Listening for command...")
                    
                    # Listen for command after wake word
                    command = self.stt_manager.listen()
                    if command:
                        command = self.normalize_text(command)
                        if command:
                            print(f"Command: {command}")
                            # Process command and get mode (avoids duplicate detect_mode call)
                            response, mode = self.process_command_with_mode(command)
                            if response:
                                speak_text(response, mode)
                            
                            # Periodic rule decay (every N commands, in background thread)
                            command_count += 1
                            if command_count >= DECAY_CHECK_INTERVAL:
                                command_count = 0
                                # Run decay in background thread (non-blocking)
                                def run_decay():
                                    try:
                                        decay_stats = apply_rule_decay()
                                        if decay_stats.get("rules_decayed", 0) > 0 or decay_stats.get("rules_deactivated", 0) > 0:
                                            print(f"[Rule Decay] {decay_stats['rules_decayed']} rules decayed, {decay_stats['rules_deactivated']} deactivated")
                                    except Exception as e:
                                        print(f"[Rule Decay] Error (non-critical): {e}")
                                threading.Thread(target=run_decay, daemon=True).start()
                    continue
                
                # Direct command without wake word (process normally)
                command = self.normalize_text(recognized_text)
                if command:
                    print(f"Command: {command}")
                    # Process command and get mode (avoids duplicate detect_mode call)
                    response, mode = self.process_command_with_mode(command)
                    if response:
                        speak_text(response, mode)
                    
                    # Periodic rule decay (every N commands, in background thread)
                    command_count += 1
                    if command_count >= DECAY_CHECK_INTERVAL:
                        command_count = 0
                        # Run decay in background thread (non-blocking)
                        def run_decay():
                            try:
                                decay_stats = apply_rule_decay()
                                if decay_stats.get("rules_decayed", 0) > 0 or decay_stats.get("rules_deactivated", 0) > 0:
                                    print(f"[Rule Decay] {decay_stats['rules_decayed']} rules decayed, {decay_stats['rules_deactivated']} deactivated")
                            except Exception as e:
                                print(f"[Rule Decay] Error (non-critical): {e}")
                        threading.Thread(target=run_decay, daemon=True).start()
                
            except KeyboardInterrupt:
                print("\n\n[SHUTDOWN] Keyboard interrupt received. Shutting down VARIX...")
                self.cleanup()
                break
            except Exception as e:
                consecutive_failures += 1
                print(f"[ERROR] Error in main loop: {e}")
                
                if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                    print(f"[ERROR] Too many consecutive failures ({consecutive_failures}). Exiting cleanly.")
                    self.cleanup()
                    break
                
                time.sleep(1)  # Brief pause before retrying
                continue

def main():
    """Main entry point"""
    try:
        varix = VarixCore()
        varix.run()
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

