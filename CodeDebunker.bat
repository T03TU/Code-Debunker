@echo off
setlocal
cd /d "%~dp0"
py -3 scripts\bootstrap.py %*
if not errorlevel 1 exit /b 0
python scripts\bootstrap.py %*
exit /b %errorlevel%
