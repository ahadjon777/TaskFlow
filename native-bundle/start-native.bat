@echo off
rem TaskFlow (Docker siz) ni ishga tushiradi. Administrator huquqi bilan ochiladi.
net session >nul 2>&1
if %errorlevel% neq 0 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
echo [1/3] Sayt serveri (Django) ishga tushmoqda...
powershell -NoProfile -Command "Start-ScheduledTask -TaskName 'TaskFlow-Web' -ErrorAction SilentlyContinue"
echo [2/3] Eslatmalar xizmati...
powershell -NoProfile -Command "Start-ScheduledTask -TaskName 'TaskFlow-Reminders' -ErrorAction SilentlyContinue"
echo [3/3] nginx (HTTPS)...
tasklist /FI "IMAGENAME eq nginx.exe" | find /I "nginx.exe" >nul
if errorlevel 1 powershell -NoProfile -Command "Start-ScheduledTask -TaskName 'TaskFlow-Nginx' -ErrorAction SilentlyContinue"
timeout /t 5 /nobreak >nul
set URL=https://192.168.51.100
if exist "D:\TaskFlow\run\site-url.txt" set /p URL=<"D:\TaskFlow\run\site-url.txt"
echo.
echo Sayt manzili: %URL%
start "" "%URL%"
exit /b
