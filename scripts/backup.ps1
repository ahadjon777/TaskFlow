# Ma’lumotlar bazasining zaxira nusxasini oladi (backups\ papkasiga).
# Ishlatish:  .\scripts\backup.ps1            (oxirgi 14 kunlik nusxalar saqlanadi)
param([int]$KeepDays = 14)

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$dir = Join-Path $root "backups"
New-Item -ItemType Directory -Force -Path $dir | Out-Null

$file = Join-Path $dir ("taskflow-" + (Get-Date -Format "yyyyMMdd-HHmm") + ".dump")
# pg_dump ikkilik (custom) formatda, kodirovka muammosiz chiqadi
cmd /c "docker compose exec -T db pg_dump -U taskflow -Fc taskflow > `"$file`""

if ((Test-Path $file) -and ((Get-Item $file).Length -gt 0)) {
    Write-Host "Zaxira saqlandi: $file" -ForegroundColor Green
    Get-ChildItem $dir -Filter "taskflow-*.dump" |
        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$KeepDays) } |
        Remove-Item -Force
} else {
    Write-Host "Zaxira olinmadi. docker compose ps bilan db ishlayotganini tekshiring." -ForegroundColor Red
    if (Test-Path $file) { Remove-Item $file -Force }
}
