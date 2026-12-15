@echo off
cd /d "%~dp0"
netstat -ano | findstr ":5556 " | findstr "LISTENING" >nul 2>&1
if errorlevel 1 (
    start /min "Advanced Chat Server" python -m advanced.server
    timeout /t 1 /nobreak >nul
)
start "" pythonw -m advanced.client_gui
start "" pythonw -m advanced.client_gui
