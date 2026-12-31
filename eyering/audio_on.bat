@echo off
chcp 65001 >nul
cd /d "%~dp0"
type nul > audio_on.txt
echo.
echo   Audio ON - laptop microphone recording is enabled.
echo   (audio_on.txt created)
echo.
echo   POST /audio/record then GET /audio/latest.wav (sec 1..60, default 10)
echo   To turn off: run audio_off.bat
echo.
pause
