# VARIX — Local-first AI Desktop Assistant

VARIX is a futuristic, holographic AI personal assistant inspired by Iron Man's JARVIS, featuring a fully immersive sci-fi interface with intelligent mode-based avatars and voice interaction.

## Key Features
- **3-Page Interface Flow**: Login → Dashboard → Chat
- **Holographic UI**: Glassmorphism design with particle effects and neon glows
- **4 Intelligent Modes**: General, Teacher, Fitness, Doctor with unique rotating avatars
- **Voice-Powered**: Click mic → Speak naturally → AI detects intent
- **Smart Context**: Remembers conversation history per mode
- **Offline-First**: Local processing with optional cloud sync

## Quickstart

Prerequisites: Python 3.9+ and Git.

1. Clone the repository

```bash
git clone https://github.com/<your-username>/<repo>.git
cd VARIX
```

2. Create and activate a virtual environment

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

3. Install dependencies

```bash
pip install -r requirements.txt
```

4. Start the server

```bash
# Using the startup script
./start_varix.sh  # macOS/Linux
# or
start_varix.bat   # Windows
```

5. Open your browser and navigate to `http://localhost:8000/login`

## User Interface Flow

### Page 1: Holographic Login
- **Visual Style**: Dark space background with animated blue/purple particle effects
- **Login Form**: Glassmorphism card with glowing borders
- **Demo Access**: Guest login with `demo@varix.ai` / `demo123`
- **Security**: End-to-end encrypted, local processing

### Page 2: Intelligent Dashboard
- **Rotating Avatar**: 3D-style avatar that changes based on selected mode
- **Mode Selection**: 4 illuminated buttons (General, Teacher, Fitness, Doctor)
- **Avatar Modes**:
  - 👨 **GENERAL**: Neutral professional assistant
  - 👨‍🏫 **TEACHER**: Education and learning mode
  - 🏋️ **FITNESS**: Workout and health mode
  - 👨‍⚕️ **DOCTOR**: Medical consultation mode

### Page 3: VARIX Chat Interface
- **Context-Aware**: Loads the selected mode and conversation history
- **Voice/Text Input**: Microphone button + text input
- **Real-time Response**: AI responds with mode-specific knowledge
- **Mode Persistence**: Avatar and behavior adapt to current context

## Quickstart (Windows / macOS / Linux)

Prerequisites: Python 3.9+ and Git.

1. Clone the repository

```bash
git clone https://github.com/<your-username>/<repo>.git
cd VARIX
```

2. Create and activate a virtual environment

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

3. Install dependencies

```bash
pip install -r requirements.txt
```

4. Copy environment template and edit (optional)

```bash
copy .env.example .env   # Windows (PowerShell) use `Copy-Item .env.example .env`
# macOS / Linux
cp .env.example .env
```

5. (Optional) Download an offline Vosk model

Download from https://alphacephei.com/vosk/models and extract to `vosk-model/` in the project root. Large models should not be committed to the repository — see `.gitignore`.

6. Run the backend

```bash
# From project root
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Then open http://localhost:8000 in your browser.

## What not to commit
- Virtual environments (`.venv`, `venv/`) — keep them out of Git
- Large model files and dataset archives — add them to `.gitignore` (already configured)
- Secrets and API keys — keep `.env` out of Git; add keys locally only

## Preparing the repo for GitHub

If you haven't created a Git repo yet, run:

```bash
git init
git add .
git commit -m "Initial commit — VARIX local AI assistant"
```

Create a new repository on GitHub (use the web UI) and then add the remote and push:

```bash
# replace with your repo URL
git remote add origin https://github.com/<your-username>/<repo>.git
git branch -M main
git push -u origin main
```

If you want to push an existing repo and avoid large files accidentally, run:

```bash
# check git status and staged files
git status
# show large files (optional)
git ls-files -s | sort -k4 -n
```

## Repository hygiene
- Use the provided `.gitignore` to exclude virtual envs, build artifacts, `node_modules/`, model files and audio archives.
- Keep small config templates (`.env.example`) in Git but never commit `.env`.
- Use GitHub Releases or external storage for large model artifacts.

## Contributing
- Open issues and PRs for bugs or improvements
- Add tests under `tests/` for new features
- Keep changes small and document new modes in `modes/`

## License
This project is provided for educational purposes. Add a LICENSE file (e.g. MIT) if you want to allow reuse.

## Support
If you need help, open an issue or contact the maintainer.

---

Thank you for using VARIX — built to be private, modular, and easy to extend.
