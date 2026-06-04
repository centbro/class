@echo off
chcp 65001 > nul
title 자동 시작 등록

echo.
echo  ========================================
echo   교육장 예약 시스템 - 자동 시작 등록
echo  ========================================
echo.

:: 기존 시작 프로그램 바로가기 제거
set "SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\교육장예약시스템.lnk"
if exist "%SHORTCUT%" del "%SHORTCUT%"

:: 기존 작업 제거 (있으면)
schtasks /delete /tn "EduReservation" /f > nul 2>&1
schtasks /delete /tn "EduReservation-Flask" /f > nul 2>&1
schtasks /delete /tn "EduReservation-Cloudflared" /f > nul 2>&1

:: 작업 스케줄러에 로그인 시 자동 실행 등록
schtasks /create /tn "EduReservation" /tr "wscript.exe /b \"%~dp0_autostart.vbs\"" /sc onlogon /ru "%USERNAME%" /rl HIGHEST /f

if %ERRORLEVEL% == 0 (
    echo  [완료] 자동 시작 등록 완료!
    echo.
    echo  * 이제 Windows에 로그인할 때마다 서버가 자동으로 실행됩니다.
    echo  * Flask 또는 Cloudflared가 충돌해도 5초 후 자동 재시작됩니다.
    echo  * 창이 뜨지 않고 백그라운드에서 조용히 실행됩니다.
) else (
    echo  [오류] 등록 실패. 이 파일을 마우스 우클릭 후 "관리자 권한으로 실행" 해주세요.
)

echo.
echo  * 등록 취소: 자동시작_해제.bat 실행
echo.
pause
