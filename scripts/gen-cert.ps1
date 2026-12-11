# O‘z-o‘zidan imzolangan HTTPS sertifikat yaratadi (Docker kerak).
# Ishlatish:  .\scripts\gen-cert.ps1 -ServerIp 192.168.1.10
param([Parameter(Mandatory = $true)][string]$ServerIp)

$root = Split-Path -Parent $PSScriptRoot
$certs = Join-Path $root "certs"
New-Item -ItemType Directory -Force -Path $certs | Out-Null

$san = "subjectAltName=IP:$ServerIp,IP:127.0.0.1,DNS:localhost"
$cmd = "apk add --no-cache openssl >/dev/null && openssl req -x509 -nodes -newkey rsa:2048 -days 825 " +
       "-keyout /certs/server.key -out /certs/server.crt -subj '/CN=TaskFlow' -addext '$san'"

docker run --rm -v "${certs}:/certs" alpine sh -c $cmd
if ($LASTEXITCODE -eq 0) {
    Write-Host "Sertifikat yaratildi: $certs" -ForegroundColor Green
    Write-Host "Eslatma: brauzer ogohlantirish beradi — bu o‘z-o‘zidan imzolangan sertifikat. Ishonchli sifatida qo‘lda o‘rnating."
} else {
    Write-Host "Sertifikat yaratilmadi. Docker ishlayotganini tekshiring." -ForegroundColor Red
}
