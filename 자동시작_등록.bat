@echo off
chcp 65001 > nul
title 자동 시작 등록

echo.
echo  컴퓨터 켤 때 서버 자동 실행 등록 중...
echo.

set STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
set TARGET=%~dp0서버시작.bat

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%STARTUP%\교육장예약시스템.lnk'); $s.TargetPath = '%TARGET%'; $s.WorkingDirectory = '%~dp0'; $s.Save()"

echo  [완료] 이제 컴퓨터를 켤 때마다 서버가 자동으로 실행됩니다.
echo.
echo  * 등록 취소하려면 자동시작_해제.bat 실행
echo.
pause
