@echo off
title one-umbrella
cd /d "%~dp0"
set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul
if not errorlevel 1 goto run
set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul
if not errorlevel 1 goto run
echo.
echo  Python 3.9 or newer was not found.
echo  1. Download it from https://www.python.org/downloads/
echo  2. In the installer, tick "Add python.exe to PATH"
echo  3. Double-click start.bat again
echo.
pause
exit /b 1
:run
%PY% launcher.py
if errorlevel 1 pause
