@echo off
cd /d "%~dp0"
call "%~dp0setup.cmd" || exit /b 1
call npm.cmd test || exit /b 1
node demo-test.js || exit /b 1
node agent-test.js || exit /b 1
.venv\Scripts\python.exe -X utf8 -m pytest tests -q || exit /b 1
.venv\Scripts\python.exe -X utf8 -m rescue.evaluation || exit /b 1
call npm.cmd run test:browser || exit /b 1
