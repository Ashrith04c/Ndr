@echo off
cd /d "%~dp0"
call "%~dp0setup.cmd" || exit /b 1
.venv\Scripts\python.exe launch.py
