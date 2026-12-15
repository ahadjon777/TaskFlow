# TaskFlow: serverda (Docker ishlayotgan PCda) internetsiz o'rnatish uchun to'plam yaratadi.
# Ishlatish (loyiha papkasida):  .\scripts\offline-export.ps1
# Natija: Desktop\TaskFlow-offline (yoki -OutDir bilan berilgan papka)
param(
    [string]$OutDir = "$env:USERPROFILE\Desktop\TaskFlow-offline",
    [switch]$SkipDbDump
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Fail($msg) { Write-Host "XATO: $msg" -ForegroundColor Red; exit 1 }

docker info *> $null
if ($LASTEXITCODE -ne 0) { Fail "Docker ishlamayapti. Docker Desktop ni ishga tushiring." }

$images = @("taskflow-backend", "taskflow-web", "taskflow-scheduler", "postgres:16-alpine")
foreach ($img in $images) {
    docker image inspect $img *> $null
    if ($LASTEXITCODE -ne 0) {
        if ($img -eq "postgres:16-alpine") {
            docker pull $img
            if ($LASTEXITCODE -ne 0) { Fail "$img yuklanmadi (internet kerak)." }
        } else {
            Fail "$img tasviri topilmadi. Avval 'docker compose build' buyrug'ini ishga tushiring."
        }
    }
}

New-Item -ItemType Directory -Force -Path "$OutDir\images", "$OutDir\agent-wheels", "$OutDir\project" | Out-Null

Write-Host "1/5 Docker tasvirlari saqlanmoqda (bir necha daqiqa olishi mumkin)..." -ForegroundColor Cyan
docker save -o "$OutDir\images\taskflow-images.tar" $images
if ($LASTEXITCODE -ne 0) { Fail "docker save ishlamadi (diskda joy yetarlimi?)." }

Write-Host "2/5 Agent kutubxonalari yuklanmoqda (Windows, Python 3.14)..." -ForegroundColor Cyan
py -3.14 -m pip download -r desktop-agent\requirements.txt -d "$OutDir\agent-wheels" --platform win_amd64 --python-version 3.14 --only-binary=:all:
if ($LASTEXITCODE -ne 0) { Fail "Agent kutubxonalarini yuklab bo'lmadi. Python 3.14 (py -3.14) o'rnatilganini tekshiring." }

Write-Host "Python o'rnatish fayli yuklanmoqda (hodim PC'lari uchun)..." -ForegroundColor Cyan
$pyInstaller = "$OutDir\installers\python-3.14.3-amd64.exe"
New-Item -ItemType Directory -Force -Path "$OutDir\installers" | Out-Null
if (-not (Test-Path $pyInstaller)) {
    Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.14.3/python-3.14.3-amd64.exe" -OutFile $pyInstaller
    if (-not (Test-Path $pyInstaller)) { Fail "Python installer yuklanmadi." }
}

Write-Host "3/5 Loyiha fayllari nusxalanmoqda..." -ForegroundColor Cyan
$items = @("docker-compose.yml", ".env", "certs", "desktop-agent", "scripts", "start-taskflow.bat", "README.md", "OFFLINE.md")
foreach ($i in $items) {
    if (Test-Path $i) { Copy-Item $i "$OutDir\project\" -Recurse -Force }
    else { Write-Host "OGOHLANTIRISH: $i topilmadi" -ForegroundColor Yellow }
}
# Foydalanuvchiga xos fayllarni to'plamga kiritmaymiz (parol va token bo'lishi mumkin)
Remove-Item "$OutDir\project\desktop-agent\config.json" -ErrorAction SilentlyContinue
Remove-Item "$OutDir\project\desktop-agent\agent.log" -ErrorAction SilentlyContinue
Remove-Item "$OutDir\project\desktop-agent\__pycache__" -Recurse -ErrorAction SilentlyContinue

$pgId = docker compose ps -q db
if ($SkipDbDump -or -not $pgId) {
    Write-Host "4/5 Baza nusxasi o'tkazib yuborildi (baza ishlamayapti yoki -SkipDbDump)." -ForegroundColor Yellow
} else {
    Write-Host "4/5 Baza nusxasi olinmoqda..." -ForegroundColor Cyan
    docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /tmp/dump.sql'
    if ($LASTEXITCODE -ne 0) { Fail "pg_dump ishlamadi." }
    docker compose cp db:/tmp/dump.sql "$OutDir\project\db-dump.sql"
}

Write-Host "5/5 Yuklangan fayllar (media) olinmoqda..." -ForegroundColor Cyan
$mediaVol = docker volume ls --format "{{.Name}}" | Where-Object { $_ -like "*_mediadata" } | Select-Object -First 1
if ($mediaVol) {
    docker run --rm -v "${mediaVol}:/app/media" -v "$OutDir\project:/out" --entrypoint sh taskflow-backend -c "tar czf /out/media.tgz -C /app/media ."
    if ($LASTEXITCODE -ne 0) { Write-Host "OGOHLANTIRISH: media nusxalanmadi." -ForegroundColor Yellow }
} else {
    Write-Host "Media hajmi topilmadi, o'tkazib yuborildi." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "TAYYOR: $OutDir" -ForegroundColor Green
Write-Host "Hodim PC'lari uchun Python: $OutDir\installers\python-3.14.3-amd64.exe"
Write-Host "Bu papkani flesh-xotira yoki tarmoq orqali internetsiz serverga ko'chiring."
Write-Host "Diqqat: .env va sertifikat ichida maxfiy ma'lumotlar bor. Papkani begona kishilarga bermang."
