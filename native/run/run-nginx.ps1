# nginx ni doimiy ishlatib turadi: to'xtasa, 30 soniyada qayta ishga tushiradi.
$base = Split-Path -Parent $PSScriptRoot
while ($true) {
    if (-not (Get-Process nginx -ErrorAction SilentlyContinue)) {
        Start-Process -FilePath "$base\nginx\nginx.exe" -ArgumentList "-p", "$base\nginx\" -WorkingDirectory "$base\nginx" -WindowStyle Hidden
    }
    Start-Sleep -Seconds 30
}
