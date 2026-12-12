@echo off
cd /d "%~dp0"
set "PY=python"
python -c "import sys" >nul 2>nul || set "PY=py -3"
echo Starting the Backroom model and opening its chat page...
echo (127.0.0.1:8081 is the model API, not a website - ignore any error there.)
%PY% backroom.py chat
echo.
echo Chat page opened in your browser. You can close this window - the model
echo keeps running in the background. STOP-BACKROOM.bat frees the VRAM.
echo (If anything above failed, this window stays open so you can read it.)
pause
