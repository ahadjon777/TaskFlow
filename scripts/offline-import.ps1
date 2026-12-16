# TaskFlow: internetsiz serverda to'plamni tiklaydi.
# Ishlatish:  .\scripts\offline-import.ps1 -BundleDir "E:\TaskFlow-offline" -ProjectDir "D:\Projects\TaskFlow"
param(
    [Parameter(Mandatory = $true)][string]$BundleDir,
    [string]$ProjectDir = "D:\Projects\TaskFlow"
)
$ErrorActionPreference = "Stop"

function Fail($msg) { Write-Host "XATO: $msg" -ForegroundColor Red; exit 1 }

docker info *> $null
if ($LASTEXITCODE -ne 0) { Fail "Docker ishlamayapti. Docker Desktop ni ishga tushiring." }

$tar = Join-Path $BundleDir "images\taskflow-images.tar"
if (-not (Test-Path $tar)) { Fail "$tar topilmadi." }
if (-not (Test-Path $ProjectDir)) { New-Item -ItemType Directory -Force -Path $ProjectDir | Out-Null }

Write-Host "1/6 Docker tasvirlari yuklanmoqda..." -ForegroundColor Cyan
docker load -i $tar
if ($LASTEXITCODE -ne 0) { Fail "docker load ishlamadi." }

Write-Host "2/6 Loyiha fayllari ko'chirilmoqda..." -ForegroundColor Cyan
Copy-Item "$BundleDir\project\*" $ProjectDir -Recurse -Force
if (Test-Path "$BundleDir\agent-wheels") {
    New-Item -ItemType Directory -Force -Path "$ProjectDir\desktop-agent\wheels" | Out-Null
    Copy-Item "$BundleDir\agent-wheels\*" "$ProjectDir\desktop-agent\wheels" -Force
}
Set-Location $ProjectDir

Write-Host "3/6 Baza ishga tushirilmoqda..." -ForegroundColor Cyan
docker compose up -d db
if ($LASTEXITCODE -ne 0) { Fail "Bazani ishga tushirib bo'lmadi." }
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    docker compose exec -T db pg_isready -U postgres *> $null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $ready) { Fail "Baza tayyor bo'lmadi. 'docker compose logs db' ni tekshiring." }

if (Test-Path "$BundleDir\project\db-dump.sql") {
    Write-Host "4/6 Baza ma'lumotlari tiklanmoqda..." -ForegroundColor Cyan
    docker compose cp "$BundleDir\project\db-dump.sql" db:/tmp/dump.sql
    docker compose exec -T db sh -c 'psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /tmp/dump.sql' *> $null
    if ($LASTEXITCODE -ne 0) { Write-Host "OGOHLANTIRISH: baza tiklashda ogohlantirish chiqdi, loglarni tekshiring." -ForegroundColor Yellow }
} else {
    Write-Host "4/6 Baza nusxasi yo'q, yangi bo'sh baza ishlatiladi." -ForegroundColor Yellow
}

Write-Host "5/6 Barcha konteynerlar ishga tushirilmoqda (qayta qurmasdan)..." -ForegroundColor Cyan
docker compose up -d --no-build
if ($LASTEXITCODE -ne 0) { Fail "docker compose up ishlamadi." }

if (Test-Path "$BundleDir\project\media.tgz") {
    $mediaVol = docker volume ls --format "{{.Name}}" | Where-Object { $_ -like "*_mediadata" } | Select-Object -First 1
    if ($mediaVol) {
        docker run --rm -v "${mediaVol}:/app/media" -v "$BundleDir\project:/in" --entrypoint sh taskflow-backend -c "tar xzf /in/media.tgz -C /app/media"
    }
}

Write-Host "6/6 Sertifikat ishonchli qilinmoqda..." -ForegroundColor Cyan
if (Test-Path "$ProjectDir\scripts\trust-cert.ps1") {
    powershell -ExecutionPolicy Bypass -File "$ProjectDir\scripts\trust-cert.ps1"
}

Write-Host ""
Write-Host "TAYYOR. Brauzerda oching: https://192.168.51.100" -ForegroundColor Green
