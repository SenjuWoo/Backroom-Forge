@echo off
setlocal
set "BR_PY=python"
python -c "import sys" >nul 2>nul || set "BR_PY=py -3"
%BR_PY% "%~dp0backroom.py" %*
