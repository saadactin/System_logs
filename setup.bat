@echo off
REM Windows Event Log Monitor Setup Script
REM This script helps set up the application environment

echo ================================================
echo Windows Event Log Monitor Setup
echo ================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo Python is installed
python --version
echo.

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: pip is not available
    pause
    exit /b 1
)

echo pip is available
echo.

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo Virtual environment created successfully
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo Virtual environment activated
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install requirements
echo Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install requirements
    echo Please check your internet connection and try again
    pause
    exit /b 1
)

echo Dependencies installed successfully
echo.

REM Check for PostgreSQL
echo Checking for PostgreSQL...
psql --version >nul 2>&1
if errorlevel 1 (
    echo WARNING: PostgreSQL command line tools not found in PATH
    echo Please ensure PostgreSQL is installed and configured
    echo.
) else (
    echo PostgreSQL tools found
    psql --version
    echo.
)

REM Create logs directory
if not exist "logs" (
    echo Creating logs directory...
    mkdir logs
)

echo.
echo ================================================
echo Setup completed successfully!
echo ================================================
echo.
echo Next steps:
echo 1. Configure your PostgreSQL database:
echo    - Create database: SystemLogs
echo    - Create user: migration_user
echo    - Set password: StrongPassword123
echo.
echo 2. Initialize the database:
echo    python app.py init-db
echo.
echo 3. Test event log access:
echo    python app.py test-logs
echo.
echo 4. Start the application:
echo    python app.py
echo.
echo The application will be available at: http://localhost:5000
echo.
echo Press any key to exit...
pause >nul