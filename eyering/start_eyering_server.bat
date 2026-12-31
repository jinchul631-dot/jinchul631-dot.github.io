@echo off
chcp 65001 >nul
title EyeRing Server
cd /d "%~dp0"

echo Connecting Tailscale...
where tailscale >nul 2>nul && tailscale up

echo Starting Tailscale Funnel on port 8080...
where tailscale >nul 2>nul && tailscale funnel --bg 8080

echo Enabling remote control (control_on.txt)...
echo on>"%~dp0control_on.txt"
if exist "%~dp0paused.txt" del /q "%~dp0paused.txt"

rem find python 3: try "python" first, then "py -3"
python -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>nul
if not errorlevel 1 (
    python eyering_server.py
    goto done
)
py -3 -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>nul
if not errorlevel 1 (
    py -3 eyering_server.py
    goto done
)

echo.
echo Python 3 not found. Please install Python 3 from Microsoft Store.
echo.

:done
echo.
pause
