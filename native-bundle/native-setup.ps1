# TaskFlow (Docker siz) ORNATISH. Administrator sifatida ishga tushiring.
# Ishlatish (native-bundle papkasida), faqat bitta buyruq:
#   powershell -NoProfile -ExecutionPolicy Bypass -File ".\native-setup.ps1"
# IP va portlar avtomatik aniqlanadi. Xohlasangiz qo'lda berishingiz ham mumkin:
#   -ServerIp 192.168.51.100 -HttpsPort 8443 -HttpPort 8080
param(
    [string]$BundleDir = $PSScriptRoot,
    [string]$InstallDir = "D:\TaskFlow",
    [string]$ServerIp = "",
    [int]$HttpsPort = 0,
    [int]$HttpPort = 0
)
$ErrorActionPreference = "Stop"
function Fail($msg) { Write-Host "XATO: $msg" -ForegroundColor Red; exit 1 }
function Test-PortFree([int]$p) {
    # Haqiqatan ochib ko'ramiz: Windows ruxsat bermasa (10013) yoki band bo'lsa, bo'sh emas
    try { $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Any, $p); $l.Start(); $l.Stop(); return $true }
    catch { return $false }
}
function Select-FreePort([int[]]$candidates) {
    foreach ($p in $candidates) { if (Test-PortFree $p) { return $p } }
    Fail "Bo'sh port topilmadi: $($candidates -join ', ')"
}

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) { Fail "PowerShell'ni administrator sifatida oching." }

Write-Host "0/7 Tekshiruv: eski nginx to'xtatilmoqda, IP va portlar aniqlanmoqda..." -ForegroundColor Cyan
Get-Process nginx -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1
if (-not $ServerIp) {
    $ServerIp = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -match '^(192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[01])\.)' -and $_.InterfaceAlias -notmatch 'vEthernet|Loopback|Docker|WSL' } |
        Select-Object -First 1).IPAddress
    if (-not $ServerIp) { Fail "Server IP aniqlanmadi. -ServerIp 192.168.x.x parametrini bering." }
}
if ($HttpsPort -eq 0) { $HttpsPort = Select-FreePort @(443, 8443, 9443, 10443) }
if ($HttpPort -eq 0)  { $HttpPort  = Select-FreePort @(80, 8080, 8081, 9080) }
Write-Host "   IP: $ServerIp   HTTPS port: $HttpsPort   HTTP port: $HttpPort"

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
if (-not $py) { Fail "Python o'rnatilmagan. $BundleDir\installers\python-3.14.3-amd64.exe ni o'rnating (Add to PATH belgilang)." }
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
if ($LASTEXITCODE -ne 0) { Fail "Kutubxonalar o'rnatilmadi (yuqoridagi ERROR qatorini qarang)." }

Write-Host "3/7 Sertifikat (HTTPS)..." -ForegroundColor Cyan
$certDir = "$BundleDir\certs"
$ipFile = "$certDir\server-ip.txt"
$oldIp = if (Test-Path $ipFile) { (Get-Content $ipFile -Raw).Trim() } else { "" }
if (-not (Test-Path "$certDir\server.crt") -or -not (Test-Path "$certDir\server.key") -or $oldIp -ne $ServerIp) {
    New-Item -ItemType Directory -Force -Path $certDir | Out-Null
    & "$InstallDir\venv\Scripts\python.exe" "$BundleDir\make-cert.py" $ServerIp $certDir
    if ($LASTEXITCODE -ne 0) { Fail "Sertifikat yaratilmadi." }
    Set-Content -Encoding ASCII $ipFile $ServerIp
}
robocopy $certDir "$InstallDir\certs" /E | Out-Null

Write-Host "4/7 Sozlamalar va baza..." -ForegroundColor Cyan
$key = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 60 | ForEach-Object { [char]$_ })
$siteUrl = if ($HttpsPort -eq 443) { "https://$ServerIp" } else { "https://${ServerIp}:$HttpsPort" }
@"
`$env:DJANGO_DEBUG = "0"
`$env:DJANGO_SECRET_KEY = "$key"
`$env:DJANGO_ALLOWED_HOSTS = "${ServerIp},localhost,127.0.0.1"
`$env:DJANGO_CSRF_TRUSTED_ORIGINS = "$siteUrl"
`$env:MEDIA_ROOT = "$InstallDir\media"
`$env:AGENT_KIT_DIR = "$InstallDir\app\desktop-agent"
`$env:CERT_PATH = "$InstallDir\certs\server.crt"
`$env:PYTHONIOENCODING = "utf-8"
"@ | Set-Content -Encoding UTF8 "$InstallDir\run\env.ps1"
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
$testOk = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $prevEAP
if (-not $testOk) { Fail "nginx konfiguratsiyasi xato (yuqoridagi matnni qarang)." }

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
    -Action (New-ScheduledTaskAction -Execute $ps -Argument "$psArgs `"$InstallDir\run\run-nginx.ps1`"") | Out-Null
# Server uxlab qolmasligi uchun (elektr va tarmoq ishlashi davomida)
powercfg /change standby-timeout-ac 0 | Out-Null
powercfg /change hibernate-timeout-ac 0 | Out-Null

Write-Host "7/7 Xizmatlar ishga tushirilmoqda..." -ForegroundColor Cyan
Start-ScheduledTask -TaskName "TaskFlow-Web"
Start-ScheduledTask -TaskName "TaskFlow-Reminders"
Start-ScheduledTask -TaskName "TaskFlow-Nginx"

$url = $siteUrl
Set-Content -Encoding ASCII "$InstallDir\run\site-url.txt" $url
Write-Host ""
Write-Host "TAYYOR! Sayt manzili: $url" -ForegroundColor Green
Write-Host "Superadmin yaratish uchun:"
Write-Host "  cd $InstallDir\app\backend"
Write-Host "  . $InstallDir\run\env.ps1; $InstallDir\venv\Scripts\python.exe manage.py createsuperuser"
