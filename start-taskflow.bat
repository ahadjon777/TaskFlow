@echo off
setlocal
cd /d "%~dp0"
set "DOCKER_EXE=%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe"

echo ============================================
echo TaskFlow serverini ishga tushirish
echo ============================================

where docker >nul 2>&1
if errorlevel 1 goto nodocker

docker info >nul 2>&1
if not errorlevel 1 goto dockerready

echo [1/5] Docker ishlamayapti. Docker Desktop ochilmoqda...
if exist "%DOCKER_EXE%" goto startdocker
echo XATO: Docker Desktop topilmadi: %DOCKER_EXE%
goto fail

:startdocker
start "" "%DOCKER_EXE%"
set /a WAITED=0

:waitdocker
timeout /t 5 /nobreak >nul
set /a WAITED+=5
docker info >nul 2>&1
if not errorlevel 1 goto dockerready
if %WAITED% GEQ 300 goto dockerfail
echo    ... Docker tayyorlanmoqda, %WAITED% soniya o'tdi
goto waitdocker

:dockerfail
echo XATO: Docker 5 daqiqada ishga tushmadi. Docker Desktop oynasini tekshiring.
goto fail

:nodocker
echo XATO: docker buyrug'i topilmadi. Docker Desktop o'rnatilganini tekshiring.
goto fail

:dockerready
echo [1/5] Docker tayyor.
echo [2/5] Konteynerlar ishga tushirilmoqda...
set "COMPOSE=docker compose"
docker compose version >nul 2>&1
if not errorlevel 1 goto composeok
docker-compose version >nul 2>&1
if not errorlevel 1 goto composelegacy
echo XATO: Docker Compose topilmadi.
echo   1) Docker Desktop ni eng yangi versiyaga yangilang.
echo   2) Docker Desktop - Settings - General da "Use Docker Compose V2" yoqilgan bo'lsin.
echo   3) Terminalda tekshiring: docker compose version
echo   Quyidagi natijani administratorga yuboring: where docker
where docker
goto fail

:composelegacy
set "COMPOSE=docker-compose"

:composeok
echo Docker Compose versiyasi:
%COMPOSE% version
%COMPOSE% up -d
if errorlevel 1 goto composefail
echo [3/5] Konteynerlar holati:
%COMPOSE% ps
echo [4/5] Bildirishnoma agenti ishga tushirilmoqda...
if not exist "desktop-agent\config.json" goto noconfig
start "TaskFlow agent" cmd /k "cd /d %~dp0desktop-agent && py -m pip install -q requests winotify pyttsx3 && py -u taskflow_agent.py"
goto site

:noconfig
echo OGOHLANTIRISH: desktop-agent\config.json topilmadi. Agent ishga tushmadi.
echo   Server ishlayapti, agentni alohida o'rnating.
goto site

:composefail
echo XATO: docker compose up ishlamadi. Yuqoridagi xabarni o'qing.
goto fail

:site
echo [5/5] Sayt ochilmoqda...
start "" "https://192.168.51.100"
echo.
echo TaskFlow ishga tushdi.
goto end

:fail
echo.
echo Jarayon to'xtadi. Yuqoridagi xato matnini administratorga yuboring.

:end
echo.
pause
endlocal
