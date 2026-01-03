"""
ui/reminder_popup.py
Simple Tkinter Popup for Displaying Reminders
Shows reminder text and time in a non-intrusive window
"""

import tkinter as tk
from datetime import datetime
from typing import Optional


class ReminderPopup:
    """Simple popup window for displaying reminders"""
    
    def __init__(self):
        """Initialize popup (lazy initialization)"""
        self.window: Optional[tk.Tk] = None
    
    def show(self, reminder_text: str, remind_time: datetime):
        """
        Show a reminder popup
        
        Args:
            reminder_text: Text to display
            remind_time: When the reminder is scheduled
        """
        try:
            # Create or reuse window
            if self.window is None or not self.window.winfo_exists():
                self.window = tk.Tk()
                self.window.title("VARIX Reminder")
                self.window.attributes("-topmost", True)  # Always on top
                
                # Make window small and position at top-right
                width = 400
                height = 150
                screen_width = self.window.winfo_screenwidth()
                x = screen_width - width - 20
                y = 20
                self.window.geometry(f"{width}x{height}+{x}+{y}")
            
            # Clear existing widgets
            for widget in self.window.winfo_children():
                widget.destroy()
            
            # Create title label
            title_label = tk.Label(
                self.window,
                text="🔔 Reminder",
                font=("Arial", 14, "bold"),
                fg="#2c3e50"
            )
            title_label.pack(pady=(10, 5))
            
            # Create reminder text label
            text_label = tk.Label(
                self.window,
                text=reminder_text,
                font=("Arial", 12),
                wraplength=350,
                justify="center",
                fg="#34495e"
            )
            text_label.pack(pady=5)
            
            # Create time label
            time_str = remind_time.strftime("%I:%M %p")
            time_label = tk.Label(
                self.window,
                text=f"⏰ {time_str}",
                font=("Arial", 10),
                fg="#7f8c8d"
            )
            time_label.pack(pady=5)
            
            # Create close button
            close_button = tk.Button(
                self.window,
                text="OK",
                command=self._close,
                bg="#3498db",
                fg="white",
                font=("Arial", 10, "bold"),
                width=10,
                height=1
            )
            close_button.pack(pady=10)
            
            # Auto-close after 10 seconds
            self.window.after(10000, self._close)
            
            # Show window
            self.window.update()
            self.window.deiconify()
            
        except Exception as e:
            print(f"✗ Error showing reminder popup: {e}")
            # Fallback: just print to console
            print(f"🔔 REMINDER: {reminder_text} at {remind_time.strftime('%I:%M %p')}")
    
    def _close(self):
        """Close the popup window"""
        try:
            if self.window and self.window.winfo_exists():
                self.window.withdraw()  # Hide instead of destroy
        except Exception as e:
            print(f"✗ Error closing popup: {e}")


# Global instance
_popup = None

def show_reminder_popup(text: str, remind_time: datetime):
    """
    Show a reminder popup (convenience function)
    
    Args:
        text: Reminder text
        remind_time: When the reminder is scheduled
    """
    global _popup
    if _popup is None:
        _popup = ReminderPopup()
    _popup.show(text, remind_time)

