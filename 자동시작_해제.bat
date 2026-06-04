@echo off
chcp 65001 > nul
title 자동 시작 해제

schtasks /delete /tn "EduReservation" /f > nul 2>&1
schtasks /delete /tn "EduReservation-Flask" /f > nul 2>&1
schtasks /delete /tn "EduReservation-Cloudflared" /f > nul 2>&1

set "SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\교육장예약시스템.lnk"
if exist "%SHORTCUT%" del "%SHORTCUT%"

echo  [완료] 자동 시작이 해제되었습니다.
echo.
pause
