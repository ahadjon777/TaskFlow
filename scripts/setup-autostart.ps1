# TaskFlow: kompyuter yonganda Docker va sayt tez ochilishi uchun qulayliklar.
# Ishlatish (PowerShell, loyiha papkasida):  .\scripts\setup-autostart.ps1
# Ixtiyoriy parametr:  -Url "https://192.168.51.100"
param(
    [string]$Url = "https://192.168.51.100"
)
$ErrorActionPreference = "Stop"

# 1) Ish stolida bitta bosishda ochiladigan "TaskFlow" yorliq
$desktop = [Environment]::GetFolderPath("Desktop")
$urlFile = Join-Path $desktop "TaskFlow.url"
Set-Content -Path $urlFile -Encoding ASCII -Value @(
    "[InternetShortcut]",
    "URL=$Url"
)
Write-Host "Ish stolida yorliq yaratildi: $urlFile" -ForegroundColor Green

# 2) Docker Desktop kompyuter yonganda o'zi ochilsin (Startup papkasi orqali)
$dockerExe = "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
if (-not (Test-Path $dockerExe)) {
    $dockerExe = "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe"
}
if (Test-Path $dockerExe) {
    $startup = [Environment]::GetFolderPath("Startup")
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut((Join-Path $startup "Docker Desktop.lnk"))
    $link.TargetPath = $dockerExe
    $link.Save()
    Write-Host "Docker Desktop kirishda ochiladigan qilindi." -ForegroundColor Green
} else {
    Write-Host "Docker Desktop topilmadi. Uni qo'lda o'rnating yoki yo'lni tekshiring." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Eslatma: Docker Desktop sozlamasida 'Start Docker Desktop when you sign in' yoqilgan bo'lsin."
Write-Host "Agent avtomatik ishga tushishi uchun install-agent.ps1 ni bir marta ishga tushiring."
