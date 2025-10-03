@echo off
REM Quick start script for Windows Event Log Monitor

echo Starting Windows Event Log Monitor...
echo.

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo ERROR: Virtual environment not found
    echo Please run setup.bat first
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if this is first run
if not exist "logs" mkdir logs

echo Virtual environment activated
echo Starting Flask application...
echo.
echo Application will be available at: http://localhost:5000
echo Press Ctrl+C to stop the application
echo.

REM Start the application
python app.py

echo.
echo Application stopped.
pause