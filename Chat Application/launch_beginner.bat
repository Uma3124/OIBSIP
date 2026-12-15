@echo off
cd /d "%~dp0"
start "Beginner Chat Server" cmd /k python -m beginner.server
timeout /t 1 /nobreak >nul
start "Beginner Client - Alice" cmd /k python -m beginner.client --username Alice
start "Beginner Client - Bob" cmd /k python -m beginner.client --username Bob
