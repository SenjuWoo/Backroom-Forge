@echo off
cd /d "%~dp0"
python backroom.py install %*
if errorlevel 1 (
  echo.
  echo Install did not finish cleanly - see output above.
  pause
)
