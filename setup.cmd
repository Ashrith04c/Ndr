@echo off
cd /d "%~dp0"
where node.exe >nul || (echo Install Node.js 24 first. & exit /b 1)
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || exit /b 1
)
if not exist ".venv\rescue-installed" (
    .venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
    echo installed>.venv\rescue-installed
)
if not exist node_modules\.bin\tsc.cmd call npm.cmd ci --ignore-scripts
if not exist node_modules\.bin\tsc.cmd exit /b 1
if not exist .env copy .env.example .env >nul
call npm.cmd run build || exit /b 1
exit /b 0
