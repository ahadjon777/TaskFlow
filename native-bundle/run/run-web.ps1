# TaskFlow Django serveri (Waitress), 127.0.0.1:8000. Task Scheduler ishga tushiradi.
$base = Split-Path -Parent $PSScriptRoot
. "$base\run\env.ps1"
Set-Location "$base\app\backend"
& "$base\venv\Scripts\python.exe" -m waitress --listen=127.0.0.1:8000 config.wsgi:application *>> "$base\logs\web.log"
