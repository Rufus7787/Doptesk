@echo off
REM Start de servicedesk-demo. Dubbelklik of draai vanuit een terminal.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Virtuele omgeving aanmaken...
    python -m venv .venv || (echo Python niet gevonden. Installeer Python 3.11+ van python.org & pause & exit /b 1)
    echo [2/3] Pakketten installeren...
    .venv\Scripts\python.exe -m pip install --quiet -r requirements.txt
)

if not exist "app\servicedesk.db" (
    echo [3/3] Neptickets genereren...
    .venv\Scripts\python.exe app\genereer_data.py
)

echo.
echo Servicedesk draait op http://127.0.0.1:8000  (stoppen met Ctrl+C)
start "" http://127.0.0.1:8000
cd app
..\.venv\Scripts\python.exe -m uvicorn server:app --port 8000 --reload
