# VARIX Reminder System

Complete SQLite-based reminder system with automatic scheduling and triggers.

## 📁 Files Created

1. **`core/reminder_manager.py`** - SQLite database management
2. **`core/reminder_scheduler.py`** - Background scheduler (checks every 30 seconds)
3. **`core/intent_detector.py`** - Intent detection for reminder commands
4. **`ui/reminder_popup.py`** - Tkinter popup UI for reminders
5. **`reminder_system_example.py`** - Complete integration example

## 🗄️ Database

- **Location**: `data/reminders.db`
- **Table**: `reminders`
- **Columns**:
  - `id` (INTEGER PRIMARY KEY)
  - `text` (TEXT) - Reminder description
  - `remind_time` (DATETIME) - When to trigger
  - `created_time` (DATETIME) - When created
  - `status` (TEXT) - 'pending' or 'done'

## 🚀 Quick Start

### 1. Test the System

```bash
python reminder_system_example.py
```

This will:
- Initialize the SQLite database
- Start the background scheduler
- Show example usage

### 2. Basic Usage

```python
from core.reminder_manager import get_reminder_manager
from datetime import datetime

# Get manager
manager = get_reminder_manager()

# Add a reminder
remind_time = datetime(2026, 1, 2, 13, 20)  # Jan 2, 1:20 PM
reminder_id = manager.add_reminder("Eat lunch", remind_time)

# Get today's reminders
today_reminders = manager.get_today_reminders()
print(today_reminders)

# Mark as done
manager.mark_done(reminder_id)
```

### 3. Start Background Scheduler

```python
from core.reminder_scheduler import get_scheduler
from ui.reminder_popup import show_reminder_popup

def speak(text):
    # Your TTS function
    print(f"Speaking: {text}")

# Start scheduler
scheduler = get_scheduler(
    speak_callback=speak,
    popup_callback=show_reminder_popup
)
scheduler.start()
```

## 📝 Intent Detection

The system can detect these intents:

### ADD_REMINDER
```
"remind me to eat today at 1:20 pm"
"set reminder to call mom tomorrow at 3 PM"
"schedule a meeting tomorrow at 2:30 pm"
```

### QUERY_TODAY
```
"what tasks do I have today?"
"daily briefing"
"what's my schedule today?"
```

### CONFIRMATION
```
"yes" / "yeah" / "sure" / "okay"  → YES
"no" / "nope" / "don't" / "cancel" → NO
```

## 🔧 Integration with VARIX Backend

### Option 1: Replace Existing System (Recommended)

Update `modes/general.py` to use the new SQLite system:

```python
from core.reminder_manager import get_reminder_manager
from core.intent_detector import get_intent_detector, IntentType

class GeneralMode:
    def __init__(self):
        self.reminder_manager = get_reminder_manager()
        self.intent_detector = get_intent_detector()
    
    def _handle_create_reminder(self, user_input: str):
        result = self.intent_detector.detect(user_input)
        
        if result['intent'] == IntentType.ADD_REMINDER:
            data = result.get('data')
            if data and 'datetime' in data:
                reminder_id = self.reminder_manager.add_reminder(
                    data['text'], 
                    data['datetime']
                )
                # Format response
                return f"Okay, I will remind you to {data['text']}..."
```

### Option 2: Run Alongside Existing System

Keep both systems running (for testing/migration).

## 🔔 Scheduler Integration

Add to `backend/main.py`:

```python
from core.reminder_scheduler import get_scheduler
from voice_output import get_tts_manager
from ui.reminder_popup import show_reminder_popup

# Initialize scheduler at startup
tts_manager = get_tts_manager()

def speak_reminder(text: str):
    """Speak reminder text"""
    tts_manager.speak(text, mode="general")

def show_reminder(text: str, remind_time: datetime):
    """Show reminder popup"""
    show_reminder_popup(text, remind_time)

# Start scheduler
scheduler = get_scheduler(
    speak_callback=speak_reminder,
    popup_callback=show_reminder
)
scheduler.start()
```

## 📋 API Functions

### ReminderManager

- `add_reminder(text, remind_time)` → reminder_id
- `get_today_reminders()` → List[Dict]
- `get_due_reminders()` → List[Dict]
- `mark_done(reminder_id)` → bool
- `get_all_pending()` → List[Dict]

### ReminderScheduler

- `start()` - Start background thread
- `stop()` - Stop scheduler
- `set_speak_callback(func)` - Set TTS callback
- `set_popup_callback(func)` - Set popup callback

### IntentDetector

- `detect(text)` → Dict with 'intent', 'confidence', 'data'

## 🎯 Features

✅ **SQLite Database** - Persistent storage
✅ **Automatic Triggers** - Background scheduler checks every 30 seconds
✅ **TTS Integration** - Speaks reminders aloud
✅ **UI Popups** - Tkinter popup windows
✅ **Intent Detection** - Understands natural language
✅ **Time Parsing** - Extracts date/time from text
✅ **Status Tracking** - Marks reminders as done
✅ **No Duplicates** - Won't trigger same reminder twice

## 🔍 Example Output

### Adding Reminder
```
User: "remind me to eat today at 1:20 pm"
VARIX: "Okay, I will remind you to eat today at 1:20 PM"
```

### Query Today
```
User: "what tasks do I have today?"
VARIX: "You have 2 tasks today. Eat at 1:20 PM. Call mom at 3:00 PM."
```

### Reminder Trigger
```
🔔 Triggering reminder 1: Eat
🔊 TTS: Eat
[Popup appears]
✓ Reminder 1 marked as done
```

## 📦 Dependencies

- `sqlite3` (built-in)
- `datetime` (built-in)
- `threading` (built-in)
- `tkinter` (usually included with Python, may need: `sudo apt-get install python3-tk` on Linux)

## 🐛 Troubleshooting

### Database not created?
- Ensure `data/` directory exists
- Check file permissions

### Popup not showing?
- Install tkinter: `pip install tk` or `sudo apt-get install python3-tk`

### Scheduler not running?
- Check if thread started: `scheduler.is_running`
- Check console for errors

## 🔄 Migration from JSON System

The old system used JSON (`utils/assistant_memory.py`). To migrate:

1. Export reminders from old system
2. Import to new SQLite system
3. Update `modes/general.py` to use new system
4. Test thoroughly

## 📚 Next Steps

1. Integrate with `modes/general.py`
2. Add to `backend/main.py` startup
3. Update frontend to use new API
4. Test with voice commands
5. Deploy!

---

**The reminder system is ready to use!** 🎉

