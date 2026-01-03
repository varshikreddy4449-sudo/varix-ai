# VARIX - Windows Setup Guide

This guide will help you set up and run VARIX on Windows.

## Prerequisites

1. **Python 3.8 or higher** - Download from [python.org](https://www.python.org/downloads/)
   - During installation, check "Add Python to PATH"
   - Verify installation: Open PowerShell and run `python --version`

2. **Git** (optional) - If cloning from repository

## Installation Steps

### Step 1: Create Virtual Environment

Open PowerShell in the project directory and run:

```powershell
python -m venv .venv
```

### Step 2: Activate Virtual Environment

```powershell
.venv\Scripts\Activate.ps1
```

If you get an execution policy error, run this first:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Step 3: Install Dependencies

```powershell
pip install -r requirements.txt
```

**Note on PyAudio (Windows):**
If `pyaudio` installation fails, try one of these options:

**Option A: Use pipwin (recommended)**
```powershell
pip install pipwin
pipwin install pyaudio
```

**Option B: Download pre-built wheel**
1. Visit [https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio)
2. Download the wheel file matching your Python version (e.g., `PyAudio-0.2.14-cp39-cp39-win_amd64.whl` for Python 3.9)
3. Install it: `pip install PyAudio-0.2.14-cp39-cp39-win_amd64.whl`

**Option C: Skip PyAudio (voice input will use online SpeechRecognition)**
- The project will work without PyAudio, but offline voice recognition (Vosk) won't be available
- Online voice recognition via Google Speech API will still work

### Step 4: Run the Application

**Option A: Run via main.py (recommended)**
```powershell
python main.py
```

This will:
- Start the FastAPI backend server
- Automatically open your browser to `http://localhost:8000`

**Option B: Run backend directly**
```powershell
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

**Option C: Run GUI version (if available)**
```powershell
python gui.py
```

## Configuration (Optional)

### Environment Variables

Create a `.env` file in the project root for API keys (optional):

```env
OPENAI_API_KEY=your_openai_key_here
WEATHER_API_KEY=your_weather_api_key_here
MEDICAL_API_KEY=your_medical_api_key_here
FITNESS_API_KEY=your_fitness_api_key_here
```

The application will work without these keys, but some features may be limited.

## Troubleshooting

### Issue: "ModuleNotFoundError" when running

**Solution:** Make sure you've activated the virtual environment and installed dependencies:
```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Issue: PyAudio installation fails

**Solution:** See Step 3 above for PyAudio installation options. The app will work without PyAudio using online speech recognition.

### Issue: Port 8000 already in use

**Solution:** Either:
- Stop the other application using port 8000
- Or change the port in `config.py` (SERVER_PORT) and `main.py`

### Issue: Browser doesn't open automatically

**Solution:** Manually navigate to `http://localhost:8000` in your browser

### Issue: Voice recognition not working

**Solution:** 
- Check microphone permissions in Windows Settings
- If using offline recognition (Vosk), ensure you have a Vosk model downloaded
- Online recognition requires internet connection

## Project Structure

```
VARIX_1/
├── main.py                 # Entry point (starts server)
├── backend/
│   └── main.py            # FastAPI backend server
├── frontend/              # Web frontend files
├── modes/                 # Mode handlers (general, doctor, fitness, journal)
├── utils/                 # Utility functions
├── data/                  # Data files
├── assets/                # Images and icons
├── requirements.txt       # Python dependencies
└── .env                   # Environment variables (create this)
```

## Quick Start Summary

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
python main.py
```

## Next Steps

- Open `http://localhost:8000` in your browser
- Start chatting with VARIX!
- Try different modes: General, Doctor, Fitness, or Journal

## Support

If you encounter issues not covered here, check:
- `README.md` for general project information
- `QUICK_START.md` for quick reference
- `ARCHITECTURE.md` for technical details

