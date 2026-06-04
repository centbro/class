@echo off
chcp 65001 > nul
title 교육장 예약 시스템

echo.
echo  ========================================
echo   교육장 예약 관리 시스템
echo  ========================================
echo.

cd /d "%~dp0"

echo  [1/2] 서버 시작 중...
start "Flask Server" /min python app.py

echo  잠시 대기 중...
timeout /t 3 /nobreak > nul

echo  [2/2] 외부 접속 터널 시작 중...
echo.
echo  ----------------------------------------
echo  아래 주소로 어디서든 접속 가능합니다:
echo  https://hsworker.com
echo  ----------------------------------------
echo.

cloudflared.exe tunnel run edu-reservation

pause
