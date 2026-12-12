@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel%==0 (set PY=py) else (set PY=python)
%PY% -m pip install -q requests winotify pyttsx3
%PY% -u taskflow_agent.py
echo.
echo Agent toxtadi. Yuqoridagi xabarlarni tekshiring.
pause
