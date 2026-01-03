#!/bin/bash

echo "========================================"
echo "Starting VARIX Desktop Assistant"
echo "========================================"
echo ""
echo "Starting FastAPI server on http://localhost:8000"
echo "Open http://localhost:8000/avatar in your browser"
echo ""

cd "$(dirname "$0")"
python3 -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
