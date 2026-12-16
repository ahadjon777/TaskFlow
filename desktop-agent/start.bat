@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel%==0 (set PY=py) else (set PY=python)
%PY% -m pip install -q requests winotify pyttsx3
start "TaskFlow agent" %PY% -u taskflow_agent.py
powershell -NoProfile -Command "$c = Get-Content -Raw '%~dp0config.json' | ConvertFrom-Json; Start-Process $c.server"
exit
