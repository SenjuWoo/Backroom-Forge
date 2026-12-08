@echo off
cd /d "%~dp0"
set "PY=python"
python -c "import sys" >nul 2>nul || set "PY=py -3"
%PY% backroom.py start
pause
