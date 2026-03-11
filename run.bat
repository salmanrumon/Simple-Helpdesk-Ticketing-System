@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
    echo Creating virtual environment...
    python -m venv venv
    echo Installing dependencies...
    venv\Scripts\pip install -r requirements.txt
)
echo Starting IT Ticketing System...
echo Open http://127.0.0.1:5000 in your browser
echo.
venv\Scripts\python.exe app.py
pause
