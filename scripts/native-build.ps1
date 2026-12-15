# TAYYORLASH (internetli PCda): Docker siz o'rnatish uchun to'plam yaratadi.
# Ishlatish (loyiha papkasida):  .\scripts\native-build.ps1
param([string]$OutDir = "$env:USERPROFILE\Desktop\TaskFlow-native")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
function Fail($msg) { Write-Host "XATO: $msg" -ForegroundColor Red; exit 1 }

Write-Host "1/6 Frontend yig'ilmoqda..." -ForegroundColor Cyan
Push-Location frontend
npm ci
if ($LASTEXITCODE -ne 0) { Fail "npm ci ishlamadi." }
npm run build
if ($LASTEXITCODE -ne 0) { Fail "Frontend yig'ilmadi." }
Pop-Location

New-Item -ItemType Directory -Force -Path "$OutDir\app", "$OutDir\web", "$OutDir\certs", "$OutDir\wheels", "$OutDir\run", "$OutDir\installers" | Out-Null

Write-Host "2/6 Backend nusxalanmoqda..." -ForegroundColor Cyan
robocopy "backend" "$OutDir\app\backend" /E /XD __pycache__ media staticfiles tests /XF db.sqlite3 *.pyc | Out-Null
robocopy "desktop-agent" "$OutDir\app\desktop-agent" /E /XF config.json agent.log /XD __pycache__ wheels | Out-Null
Copy-Item "frontend\dist\*" "$OutDir\web" -Recurse -Force

Write-Host "3/6 Sertifikatlar..." -ForegroundColor Cyan
Copy-Item "certs\server.crt", "certs\server.key" "$OutDir\certs" -ErrorAction SilentlyContinue
if (-not (Test-Path "$OutDir\certs\server.crt")) { Write-Host "OGOHLANTIRISH: certs\server.crt topilmadi" -ForegroundColor Yellow }

Write-Host "4/6 Python kutubxonalari (wheel) yuklanmoqda..." -ForegroundColor Cyan
Copy-Item "native\requirements-native.txt" "$OutDir\" -Force
py -3.14 -m pip download -r native\requirements-native.txt -d "$OutDir\wheels" --platform win_amd64 --python-version 3.14 --only-binary=:all:
if ($LASTEXITCODE -ne 0) { Fail "Kutubxonalarni yuklab bo'lmadi (py -3.14 o'rnatilganini tekshiring)." }

Write-Host "5/6 nginx (Windows) yuklanmoqda..." -ForegroundColor Cyan
$nginxZip = "$OutDir\installers\nginx.zip"
Invoke-WebRequest -Uri "https://nginx.org/download/nginx-1.26.2.zip" -OutFile $nginxZip
if (-not (Test-Path $nginxZip)) { Fail "nginx yuklanmadi." }

Write-Host "6/6 Python o'rnatish fayli va ishga tushirish skriptlari..." -ForegroundColor Cyan
Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.14.3/python-3.14.3-amd64.exe" -OutFile "$OutDir\installers\python-3.14.3-amd64.exe"
Copy-Item "native\run\*.ps1" "$OutDir\run" -Force
Copy-Item "native\nginx-native.conf.tpl" "$OutDir\" -Force
Copy-Item "scripts\native-setup.ps1" "$OutDir\" -Force

Write-Host ""
Write-Host "TAYYOR: $OutDir" -ForegroundColor Green
Write-Host "Bu papkani flesh-xotiraga ko'chiring. Serverda: .\native-setup.ps1 -BundleDir <papka>"
