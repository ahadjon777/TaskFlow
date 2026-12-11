# O'z-o'zidan imzolangan HTTPS sertifikat yaratadi (Docker kerak).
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
    Write-Host "Certificate created: $certs" -ForegroundColor Green
    Write-Host "Note: the browser will show a warning - this is a self-signed certificate. Accept it in the browser."
} else {
    Write-Host "Certificate was NOT created. Check that Docker Desktop is running." -ForegroundColor Red
}
