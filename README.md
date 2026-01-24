# VARIX - Multi-Mode AI Desktop Assistant

<div align="center">

![VARIX](https://img.shields.io/badge/VARIX-AI%20Assistant-blue?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.8%2B-green?style=for-the-badge&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green?style=for-the-badge&logo=fastapi)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

**A futuristic, holographic AI personal assistant with intelligent mode-based avatars and voice interaction**

[Features](#-features) • [Installation](#-installation) • [Quick Start](#-quick-start) • [Documentation](#-documentation) • [Contributing](#-contributing)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Quick Start](#-quick-start)
- [Project Structure](#-project-structure)
- [API Documentation](#-api-documentation)
- [Development](#-development)
- [Security](#-security)
- [Contributing](#-contributing)
- [License](#-license)

## 🎯 Overview

VARIX is a comprehensive AI desktop assistant that provides intelligent, context-aware interactions through multiple specialized modes. Inspired by modern AI assistants, VARIX combines voice recognition, natural language processing, and a beautiful web interface to deliver a seamless user experience.

### Key Highlights

- **Multi-Mode Intelligence**: Automatically detects and switches between General, Doctor, Fitness, and Journal modes
- **Voice-First Interface**: Full voice input/output support with offline capabilities
- **Holographic UI**: Modern glassmorphism design with 3D avatars
- **Smart Reminders**: Natural language reminder creation and scheduling
- **Context-Aware**: Maintains conversation history and context per mode
- **Production-Ready**: Comprehensive security, logging, and error handling

## ✨ Features

### Core Capabilities

- **🎤 Voice Interaction**: Speech-to-text and text-to-speech with offline support
- **🧠 Intent Detection**: Automatic mode detection based on user input
- **💬 Multi-Mode Support**:
  - **General**: Time, weather, web browsing, email, reminders
  - **Doctor**: Medical queries, symptom analysis, health advice
  - **Fitness**: Workout plans, nutrition, exercise tracking
  - **Journal**: Emotional support, mood tracking, mental health
- **⏰ Smart Reminders**: Natural language parsing for reminder creation
- **📊 Daily Briefings**: Task summaries and scheduled reminders
- **🔒 Security**: Input validation, rate limiting, secure session management
- **📝 Comprehensive Logging**: Structured logging with error categorization

### User Interface

- **3-Page Flow**: Login → Dashboard → Chat
- **Holographic Design**: Glassmorphism with particle effects
- **Mode-Specific Avatars**: Visual representation changes per mode
- **Real-Time Updates**: Live chat interface with instant responses

## 🛠 Tech Stack

### Backend
- **FastAPI** - Modern, fast web framework
- **Uvicorn** - ASGI server
- **SpeechRecognition** - Speech-to-text processing
- **Vosk** - Offline speech recognition
- **pyttsx3** - Text-to-speech engine
- **SQLite** - Local database for reminders and memory
- **Pydantic** - Data validation

### Frontend
- **HTML5/CSS3** - Modern web standards
- **JavaScript** - Interactive UI
- **Three.js** - 3D avatar rendering

### Development Tools
- **pytest** - Testing framework
- **python-dotenv** - Environment variable management
- **dateparser** - Natural language date parsing

## 📦 Installation

### Prerequisites

- **Python** 3.8 or higher
- **Git** for cloning the repository
- **Virtual Environment** (recommended)

### Step-by-Step Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/varshikreddy512-alt/VARIX_3.git
   cd VARIX_3
   ```

2. **Create and activate virtual environment**

   **Windows (PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **Windows (CMD):**
   ```cmd
   python -m venv .venv
   .venv\Scripts\activate.bat
   ```

   **macOS/Linux:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   # Windows
   Copy-Item .env.example .env
   
   # macOS/Linux
   cp .env.example .env
   ```

5. **Edit `.env` file** (optional)
   - Add your API keys for enhanced functionality
   - See [Configuration](#-configuration) section for details

6. **(Optional) Download Vosk model for offline STT**
   - Visit [Vosk Models](https://alphacephei.com/vosk/models)
   - Download a model and extract to `vosk-model/` directory
   - Large models are excluded from Git (see `.gitignore`)

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the project root (copy from `.env.example`):

```env
# OpenAI API (optional - for LLM fallback)
OPENAI_API_KEY=your_openai_api_key_here

# Medical API (optional - for doctor mode)
MEDICAL_API_KEY=your_medical_api_key_here

# Weather API (optional - OpenWeatherMap)
WEATHER_API_KEY=your_weather_api_key_here

# Fitness API (optional)
FITNESS_API_KEY=your_fitness_api_key_here

# WhatsApp API (optional)
WHATSAPP_API_KEY=your_whatsapp_api_key_here

# Email API (optional - Gmail)
EMAIL_API_KEY=your_email_api_key_here

# Google Maps API (optional)
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here

# Server Configuration
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
FRONTEND_URL=http://localhost:8000

# Default city for weather queries
DEFAULT_CITY=San Francisco
```

**Note**: All API keys are optional. The application will work with limited functionality if keys are not provided.

## 🚀 Quick Start

### Start the Server

**Option 1: Using startup scripts (Recommended)**

**Windows:**
```powershell
.\start_varix.bat
```

**macOS/Linux:**
```bash
chmod +x start_varix.sh
./start_varix.sh
```

**Option 2: Direct command**
```bash
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

### Access the Application

1. Open your browser and navigate to:
   ```
   http://localhost:8000
   ```

2. **Login Screen**: Click "INITIALIZE" to proceed

3. **Mode Selection**: Choose a mode:
   - 👨 **General** - General assistant tasks
   - 👨‍⚕️ **Doctor** - Medical consultations
   - 🏋️ **Fitness** - Workout and nutrition
   - 📔 **Journal** - Emotional support

4. **Chat Interface**: 
   - Type messages or click the 🎤 mic button for voice input
   - VARIX will respond with mode-specific intelligence

### Example Commands

- **Time & Date**: "What time is it?" / "What's the date?"
- **Weather**: "What's the weather in San Francisco?"
- **Reminders**: "Remind me to call mom at 3 PM"
- **Briefing**: "What tasks do I have today?"
- **Medical**: "I have a headache, what should I do?"
- **Fitness**: "What's a good workout for today?"

## 📁 Project Structure

```
VARIX_3/
├── assets/                 # Static assets (avatars, icons)
│   ├── avatars/           # Mode-specific avatar images
│   └── icons/             # UI icons
├── backend/               # FastAPI backend
│   ├── main.py           # Main FastAPI application
│   └── output/           # Temporary output files (gitignored)
├── core/                  # Core functionality
│   ├── intent_detector.py
│   ├── reminder_manager.py
│   ├── reminder_scheduler.py
│   └── time_parser.py
├── docs/                  # Documentation
├── frontend/              # Frontend files
│   ├── index.html        # Main UI
│   └── avatar.js         # 3D avatar rendering
├── modes/                 # Mode-specific handlers
│   ├── general.py
│   ├── doctor.py
│   ├── fitness.py
│   └── journal.py
├── tests/                # Test suite
├── ui/                    # UI components
│   └── reminder_popup.py
├── utils/                 # Utility modules
│   ├── adaptation_engine.py
│   ├── assistant_memory.py
│   ├── context_engine.py
│   ├── intelligence_core.py
│   ├── logging_system.py
│   ├── memory_db.py
│   ├── safety_filters.py
│   ├── security.py
│   └── session_manager.py
├── .env.example          # Environment template
├── .gitignore            # Git ignore rules
├── config.py             # Configuration management
├── main.py               # CLI entry point
├── requirements.txt      # Python dependencies
├── start_varix.bat       # Windows startup script
├── start_varix.sh        # Unix startup script
└── README.md             # This file
```

## 📚 API Documentation

### Main Endpoints

- `GET /` - Frontend interface
- `GET /avatar` - Avatar dashboard
- `POST /api/process` - Process user input (text or audio)
- `GET /api/reminders` - Get all reminders
- `POST /api/reminders` - Create a new reminder
- `GET /api/reminders/due` - Get due reminders
- `DELETE /api/reminders/{id}` - Delete a reminder

### API Models

See `backend/main.py` for complete API documentation. FastAPI automatically generates interactive API docs at:
```
http://localhost:8000/docs
```

## 🔧 Development

### Running Tests

```bash
pytest
```

### Code Structure

- **Mode Detection**: `mode_detector.py` - Detects user intent and selects appropriate mode
- **Assistant Manager**: `assistant_manager.py` - Coordinates between modes and core functionality
- **Voice Processing**: `voice_input.py` / `voice_output.py` - STT/TTS handling
- **Security**: `utils/security.py` - Input validation and security middleware
- **Logging**: `utils/logging_system.py` - Structured logging system

### Adding New Modes

1. Create a new file in `modes/` directory
2. Implement the mode handler class
3. Add mode keywords to `config.py` (`MODE_KEYWORDS`)
4. Update `mode_detector.py` to recognize the new mode

## 🔒 Security

VARIX implements multiple security layers:

- **Input Validation**: All user inputs are validated and sanitized
- **Rate Limiting**: API endpoints are rate-limited to prevent abuse
- **CORS Protection**: Restricted to localhost only
- **Session Management**: Secure session handling
- **Security Logging**: All security events are logged
- **No Hardcoded Secrets**: All sensitive data in environment variables

**Important**: Never commit `.env` files or API keys to version control.

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes** with proper documentation
4. **Add tests** for new functionality
5. **Commit your changes**: `git commit -m 'Add amazing feature'`
6. **Push to the branch**: `git push origin feature/amazing-feature`
7. **Open a Pull Request**

### Development Guidelines

- Follow PEP 8 style guidelines
- Add docstrings to all functions and classes
- Write tests for new features
- Update documentation as needed
- Keep commits clean and descriptive

## 📄 License

This project is provided for educational purposes. Add a LICENSE file (e.g., MIT) if you want to allow reuse.

## 🙏 Acknowledgments

- Built with FastAPI, Python, and modern web technologies
- Inspired by intelligent AI assistants
- Uses open-source libraries and tools

## 📞 Support

For issues, questions, or contributions:
- Open an issue on GitHub
- Check the documentation in `docs/` folder
- Review `QUICK_START.md` for troubleshooting

---

<div align="center">

**Built with ❤️ for intelligent, private AI assistance**

[⬆ Back to Top](#varix---multi-mode-ai-desktop-assistant)

</div>
