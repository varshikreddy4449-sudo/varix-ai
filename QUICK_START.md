# VARIX - Quick Start Guide

## 🚀 How to Run the Project

### Prerequisites
- Python 3.8 or higher
- Virtual environment (`.venv` folder)

---

### **Windows (PowerShell/CMD)**

#### Step 1: Activate Virtual Environment

**PowerShell:**
```powershell
.venv\Scripts\Activate.ps1
```

**CMD:**
```cmd
.venv\Scripts\activate.bat
```

#### Step 2: Install Dependencies (if not already installed)
```bash
pip install -r requirements.txt
```

#### Step 3: Start the Server

**Option A: Using the batch script (Recommended)**
```powershell
.\start_varix.bat
```

**Option B: Direct command**
```bash
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

---

### **Linux/Mac**

#### Step 1: Activate Virtual Environment
```bash
source .venv/bin/activate
```

#### Step 2: Install Dependencies (if not already installed)
```bash
pip install -r requirements.txt
```

#### Step 3: Start the Server

**Option A: Using the shell script (Recommended)**
```bash
chmod +x start_varix.sh
./start_varix.sh
```

**Option B: Direct command**
```bash
python3 -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

---

### **Step 4: Open in Browser**

Once the server starts, you'll see:
```
INFO: Uvicorn running on http://127.0.0.1:8000
```

**Open your browser and navigate to:**
```
http://localhost:8000/avatar
```

---

## ✅ What You Should See

1. **Login Screen** - Click "INITIALIZE" to proceed
2. **Mode Selection** - Choose a mode (Dr. Assistant, Fitness Core, Avatar Sync, Quantum Core)
3. **Main Dashboard** - The avatar will appear in the center portal
4. **Chat Interface** - Type or use the mic button to interact

---

## 🎯 Features Available

- **Voice Input**: Click the 🎤 mic button
- **Text Input**: Type in the chat input and press Enter or click "EXEC"
- **Reminders**: Say "remind me to [task] in [time]"
- **Daily Briefing**: Ask "What tasks do I have today?"
- **Mode Detection**: Automatically switches between General, Doctor, Fitness, and Journal modes

---

## 🔧 Troubleshooting

### Server won't start?
- Make sure virtual environment is activated
- Check if port 8000 is already in use
- Verify all dependencies are installed: `pip install -r requirements.txt`

### Avatar not visible?
- Check browser console for errors (F12)
- Verify `assets/avatars/avatar.glb` exists
- Make sure you're on the dashboard view (after mode selection)

### Reminders not working?
- Check that the reminder scheduler started (look for `[OK] Reminder scheduler started` in console)
- Verify SQLite database exists at `data/reminders.db`

---

## 📝 Notes

- The server runs with `--reload` flag, so it auto-restarts on code changes
- Reminder scheduler runs in background and checks every 5 seconds
- TTS (Text-to-Speech) uses `pyttsx3` for offline speech
- STT (Speech-to-Text) uses Vosk or Google Speech Recognition

---

## 🛑 To Stop the Server

Press `Ctrl + C` in the terminal where the server is running.
