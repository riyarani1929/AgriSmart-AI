@echo off
title AgriSmart AI Server
cd /d "%~dp0"
echo Starting AgriSmart AI at http://127.0.0.1:5000 ...
start "" http://127.0.0.1:5000/
"%~dp0venv\Scripts\python.exe" "%~dp0backend\app.py"
pause
