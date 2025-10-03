@echo off
REM Run the event log fetcher with Administrator privileges
echo This will fetch Security logs (requires Administrator privileges)
echo.
pause
cd /d "%~dp0"
python fetch_logs.py
pause