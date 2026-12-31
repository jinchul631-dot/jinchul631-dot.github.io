@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist audio_on.txt del audio_on.txt
echo.
echo   Audio OFF - laptop microphone recording is disabled.
echo   (audio_on.txt removed)
echo.
echo   A recording already running finishes within 60 seconds.
echo   To stop it right now: POST /audio/stop
echo   To turn on again: run audio_on.bat
echo.
pause
