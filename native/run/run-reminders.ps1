# Eslatmalarni har 10 daqiqada tekshiradi (Docker dagi scheduler o'rniga).
$base = Split-Path -Parent $PSScriptRoot
. "$base\run\env.ps1"
Set-Location "$base\app\backend"
while ($true) {
    & "$base\venv\Scripts\python.exe" manage.py send_reminders *>> "$base\logs\reminders.log"
    Start-Sleep -Seconds 600
}
