@echo off
chcp 65001 > nul
title 자동 시작 해제

set SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\교육장예약시스템.lnk

if exist "%SHORTCUT%" (
    del "%SHORTCUT%"
    echo  [완료] 자동 시작이 해제되었습니다.
) else (
    echo  등록된 자동 시작이 없습니다.
)
echo.
pause
