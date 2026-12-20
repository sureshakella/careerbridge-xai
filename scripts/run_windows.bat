@echo off
cd /d "%~dp0\.."

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

echo Installing/verifying Python dependencies...
pip install -r backend\requirements.txt

if not exist "data\careerbridge.db" (
    echo Seeding database...
    python backend\scripts\seed_jobs.py
)

if not exist "models\jobs.faiss" (
    echo Building FAISS index...
    python backend\scripts\build_index.py
)

echo.
echo Starting CareerBridge XAI at http://127.0.0.1:8000
start http://127.0.0.1:8000
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000