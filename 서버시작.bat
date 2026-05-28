@echo off
chcp 65001 > nul
title 교육장 예약 시스템

echo.
echo  ========================================
echo   교육장 예약 관리 시스템
echo  ========================================
echo.

cd /d "%~dp0"

REM 이 PC의 IP 주소 표시
echo  [접속 주소]
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4"') do (
    set IP=%%a
    setlocal enabledelayedexpansion
    set IP=!IP: =!
    echo   http://!IP!:5000
    endlocal
)
echo.
echo  위 주소를 같은 네트워크의 다른 PC 브라우저에서 열면 됩니다.
echo  이 창을 닫으면 서버가 종료됩니다.
echo.
echo  ----------------------------------------

python app.py

pause
