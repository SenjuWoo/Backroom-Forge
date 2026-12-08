@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
python -c "import sys" >nul 2>nul || set "PY=py -3"
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo Python 3.10+ was not found on PATH ^(tried "python" and "py -3"^).
  echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
%PY% backroom.py install %*
if errorlevel 1 (
  echo.
  echo Install did not finish cleanly - see output above. Logs: logs\backroom.log
  pause
  exit /b 1
)
endlocal
