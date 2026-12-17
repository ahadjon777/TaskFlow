# ORNATISH (internetsiz serverda, ADMINISTRATOR sifatida): Docker siz TaskFlow ni o'rnatadi.
# Ishlatish:  .\native-setup.ps1 -BundleDir "E:\TaskFlow-native" -ServerIp "192.168.51.100"
param(
    [Parameter(Mandatory = $true)][string]$BundleDir,
    [string]$InstallDir = "D:\TaskFlow",
    [Parameter(Mandatory = $true)][string]$ServerIp,
    [int]$HttpsPort = 443,
    [int]$HttpPort = 80
)
$ErrorActionPreference = "Stop"
function Fail($msg) { Write-Host "XATO: $msg" -ForegroundColor Red; exit 1 }

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) { Fail "PowerShell'ni administrator sifatida oching." }

$required = @(
    "$BundleDir\app\backend\manage.py",
    "$BundleDir\web\index.html",
    "$BundleDir\wheels",
    "$BundleDir\installers\nginx.zip",
    "$BundleDir\installers\python-3.14.3-amd64.exe"
)
foreach ($r in $required) {
    if (-not (Test-Path $r)) { Fail "Topilmadi: $r  (NATIVE.md ga qarang)" }
}

$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { Fail "Python o'rnatilmagan. Avval $BundleDir\installers\python-3.14.3-amd64.exe ni o'rnating (Add to PATH belgilang)." }
& py -3.14 --version *> $null
if ($LASTEXITCODE -ne 0) { Fail "Python 3.14 topilmadi. Installer ni qayta ishga tushiring." }

Write-Host "1/7 Papkalar va fayllar..." -ForegroundColor Cyan
foreach ($d in "app", "web", "nginx", "certs", "media", "logs", "run") {
    New-Item -ItemType Directory -Force -Path "$InstallDir\$d" | Out-Null
}
robocopy "$BundleDir\app" "$InstallDir\app" /E | Out-Null
robocopy "$BundleDir\web" "$InstallDir\web" /E | Out-Null
robocopy "$BundleDir\run" "$InstallDir\run" /E | Out-Null

$tmp = "$env:TEMP\taskflow-nginx"
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
Expand-Archive "$BundleDir\installers\nginx.zip" $tmp -Force
robocopy (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName "$InstallDir\nginx" /E | Out-Null

Write-Host "2/7 Python muhiti (venv) o'rnatilmoqda..." -ForegroundColor Cyan
if (-not (Test-Path "$InstallDir\venv\Scripts\python.exe")) { py -3.14 -m venv "$InstallDir\venv" }
& "$InstallDir\venv\Scripts\python.exe" -m pip install --no-index --find-links "$BundleDir\wheels" -r "$BundleDir\requirements-native.txt"
if ($LASTEXITCODE -ne 0) { Fail "Kutubxonalar o'rnatilmadi." }

if (-not (Test-Path "$BundleDir\certs\server.crt") -or -not (Test-Path "$BundleDir\certs\server.key")) {
    Write-Host "Sertifikat yaratilmoqda (HTTPS uchun)..." -ForegroundColor Cyan
    New-Item -ItemType Directory -Force -Path "$BundleDir\certs" | Out-Null
    & "$InstallDir\venv\Scripts\python.exe" "$BundleDir\make-cert.py" $ServerIp "$BundleDir\certs"
    if ($LASTEXITCODE -ne 0) { Fail "Sertifikat yaratilmadi." }
}
if (-not (Test-Path "$BundleDir\certs\server.crt")) { Fail "Sertifikat yo'q: $BundleDir\certs" }
robocopy "$BundleDir\certs" "$InstallDir\certs" /E | Out-Null

Write-Host "3/7 Sozlamalar (env.ps1) yaratilmoqda..." -ForegroundColor Cyan
$key = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 60 | ForEach-Object { [char]$_ })
@"
`$env:DJANGO_DEBUG = "0"
`$env:DJANGO_SECRET_KEY = "$key"
`$env:DJANGO_ALLOWED_HOSTS = "$ServerIp,localhost,127.0.0.1"
`$env:DJANGO_CSRF_TRUSTED_ORIGINS = "https://${ServerIp}:${HttpsPort}"
`$env:MEDIA_ROOT = "$InstallDir\media"
`$env:AGENT_KIT_DIR = "$InstallDir\app\desktop-agent"
`$env:CERT_PATH = "$InstallDir\certs\server.crt"
`$env:PYTHONIOENCODING = "utf-8"
"@ | Set-Content -Encoding UTF8 "$InstallDir\run\env.ps1"

Write-Host "4/7 Baza yaratilmoqda va static fayllar..." -ForegroundColor Cyan
. "$InstallDir\run\env.ps1"
Set-Location "$InstallDir\app\backend"
& "$InstallDir\venv\Scripts\python.exe" manage.py migrate --noinput
if ($LASTEXITCODE -ne 0) { Fail "migrate ishlamadi." }
& "$InstallDir\venv\Scripts\python.exe" manage.py collectstatic --noinput | Out-Null

Write-Host "5/7 nginx sozlanmoqda..." -ForegroundColor Cyan
$web = "$InstallDir\web" -replace '\\', '/'
$cert = "$InstallDir\certs\server.crt" -replace '\\', '/'
$keyPath = "$InstallDir\certs\server.key" -replace '\\', '/'
(Get-Content "$BundleDir\nginx-native.conf.tpl" -Raw).Replace("__WEB__", $web).Replace("__CERT__", $cert).Replace("__KEY__", $keyPath).Replace("__HTTPS__", "$HttpsPort").Replace("__HTTP__", "$HttpPort") |
    Set-Content -Encoding ASCII "$InstallDir\nginx\conf\nginx.conf"
$prevEAP = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& "$InstallDir\nginx\nginx.exe" -t -p "$InstallDir\nginx\" 2>&1 | ForEach-Object { Write-Host $_ }
$ErrorActionPreference = $prevEAP
if ($LASTEXITCODE -ne 0) { Fail "nginx konfiguratsiyasi xato. $InstallDir\nginx\logs ni tekshiring." }

Write-Host "6/7 Firewall va Task Scheduler..." -ForegroundColor Cyan
New-NetFirewallRule -DisplayName "TaskFlow HTTPS" -Direction Inbound -Protocol TCP -LocalPort $HttpsPort -Action Allow -ErrorAction SilentlyContinue | Out-Null
New-NetFirewallRule -DisplayName "TaskFlow HTTP" -Direction Inbound -Protocol TCP -LocalPort $HttpPort -Action Allow -ErrorAction SilentlyContinue | Out-Null
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero)
$trigger = New-ScheduledTaskTrigger -AtStartup
$ps = "powershell.exe"
$psArgs = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File"
Register-ScheduledTask -TaskName "TaskFlow-Web" -Trigger $trigger -Settings $settings -User "SYSTEM" -RunLevel Highest -Force `
    -Action (New-ScheduledTaskAction -Execute $ps -Argument "$psArgs `"$InstallDir\run\run-web.ps1`"") | Out-Null
Register-ScheduledTask -TaskName "TaskFlow-Reminders" -Trigger $trigger -Settings $settings -User "SYSTEM" -RunLevel Highest -Force `
    -Action (New-ScheduledTaskAction -Execute $ps -Argument "$psArgs `"$InstallDir\run\run-reminders.ps1`"") | Out-Null
Register-ScheduledTask -TaskName "TaskFlow-Nginx" -Trigger $trigger -Settings $settings -User "SYSTEM" -RunLevel Highest -Force `
    -Action (New-ScheduledTaskAction -Execute "$InstallDir\nginx\nginx.exe" -Argument "-p `"$InstallDir\nginx\`"" -WorkingDirectory "$InstallDir\nginx") | Out-Null

Write-Host "7/7 Xizmatlar ishga tushirilmoqda..." -ForegroundColor Cyan
Start-ScheduledTask -TaskName "TaskFlow-Web"
Start-ScheduledTask -TaskName "TaskFlow-Reminders"
Start-ScheduledTask -TaskName "TaskFlow-Nginx"

Write-Host ""
Write-Host "TAYYOR. Endi superadmin yarating:" -ForegroundColor Green
Write-Host "  cd $InstallDir\app\backend"
Write-Host "  . $InstallDir\run\env.ps1; $InstallDir\venv\Scripts\python.exe manage.py createsuperuser"
Write-Host "Brauzerda oching: https://${ServerIp}:${HttpsPort}"
