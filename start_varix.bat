@echo off
echo ========================================
echo Starting VARIX Desktop Assistant
echo ========================================
echo.
echo Starting FastAPI server on http://localhost:8000
echo Open http://localhost:8000/avatar in your browser
echo.
cd /d %~dp0
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
pause
