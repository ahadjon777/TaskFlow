# TaskFlow Windows agentini o'rnatadi: kutubxonalar + tizimga kirganda avtomatik ishga tushish.
# Ishlatish:  .\install-agent.ps1
$ErrorActionPreference = "Stop"
$here = $PSScriptRoot

$pythonw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $pythonw) {
    Write-Host "pythonw.exe topilmadi. Python 3.10+ o'rnating (python.org) va 'Add to PATH' ni belgilang." -ForegroundColor Red
    exit 1
}

& $pythonw -m pip --version *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "pip topilmadi. Python'ni qayta o'rnating (pip bilan)." -ForegroundColor Red
    exit 1
}

$wheels = Join-Path $here "wheels"
if (Test-Path $wheels) {
    # Internetsiz rejim: kutubxonalar wheels papkasidan o'rnatiladi
    & $pythonw -m pip install --quiet --no-index --find-links $wheels requests winotify pyttsx3 pywin32 comtypes
} else {
    & $pythonw -m pip install --quiet requests winotify pyttsx3
}
if ($LASTEXITCODE -ne 0) { Write-Host "Kutubxonalarni o'rnatib bo'lmadi." -ForegroundColor Red; exit 1 }

if (-not (Test-Path (Join-Path $here "config.json"))) {
    Copy-Item (Join-Path $here "config.example.json") (Join-Path $here "config.json")
    Write-Host "config.json yaratildi. Uni oching: login va parolni yozing (parol bir marta ishlatiladi), keyin scriptni qayta ishga tushiring." -ForegroundColor Yellow
    notepad (Join-Path $here "config.json")
    exit 0
}

$script = Join-Path $here "taskflow_agent.py"
$action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`"" -WorkingDirectory $here
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "TaskFlowAgent" -Action $action -Trigger $trigger -Settings $settings -Description "TaskFlow ovozli bildirishnomalari" -Force | Out-Null

Start-ScheduledTask -TaskName "TaskFlowAgent"
Write-Host "TaskFlow agenti o'rnatildi va ishga tushdi. Tizimga kirganda avtomatik ishlaydi." -ForegroundColor Green
Write-Host "Loglar: $here\agent.log"
Write-Host "Agent ishlayotganini tekshirish uchun agent.log ni oching. Parol config.json dan avtomatik o'chiriladi."
