@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else (
  set "PY=py"
)
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 pause & exit /b 1
"%PY%" bot.py
pause
