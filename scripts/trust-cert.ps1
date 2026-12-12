# TaskFlow sertifikatini shu kompyuter ishonchli ro'yxatiga qo'shadi.
# Natijada brauzerda "xavfsiz emas" ogohlantirishi chiqmaydi.
# Ishlatish (loyiha papkasida):  .\scripts\trust-cert.ps1
param(
    [string]$CertPath = "$PSScriptRoot\..\certs\server.crt"
)
$ErrorActionPreference = "Stop"

if (-not (Test-Path $CertPath)) {
    Write-Host "Sertifikat topilmadi: $CertPath" -ForegroundColor Red
    Write-Host "Avval scripts\gen-cert.ps1 ni ishga tushiring."
    exit 1
}

Import-Certificate -FilePath (Resolve-Path $CertPath) -CertStoreLocation Cert:\CurrentUser\Root | Out-Null
Write-Host "Sertifikat ishonchli ro'yxatga qo'shildi. Brauzerni qayta oching." -ForegroundColor Green
