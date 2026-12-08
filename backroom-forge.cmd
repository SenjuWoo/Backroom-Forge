@echo off
setlocal
set "BR_PY=python"
where python >nul 2>nul || set "BR_PY=py -3"
%BR_PY% "%~dp0backroom.py" %*
