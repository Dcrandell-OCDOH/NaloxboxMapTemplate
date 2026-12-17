@echo off
setlocal
REM Double-click this file on Windows to open the NaloxBox Map Setup Wizard.
REM The first time, it also installs the free helper tools the map needs
REM (listed in tools\requirements.txt). After that it opens straight away.
cd /d "%~dp0"
title NaloxBox Map Setup

REM Find a working Python. ("python" alone can be a Microsoft Store shortcut
REM that isn't really installed, so each one is test-run before it is used.)
set "PY="
py -3 -c "import sys" >nul 2>&1 && set "PY=py -3"
if not defined PY (
  python -c "import sys" >nul 2>&1 && set "PY=python"
)
if not defined PY goto :no_python

echo NaloxBox Map Setup
echo.

REM Step 1: install the helper tools if any are missing (progress shows here)
%PY% tools\install_tools.py --if-needed
if errorlevel 1 goto :install_failed

REM Step 2: open the setup window
echo.
echo Opening the setup window... (you can leave this window open)
%PY% tools\setup_wizard.py
if errorlevel 1 (
  echo.
  echo Setup closed with an error. See the messages above.
  pause
)
exit /b 0

:install_failed
echo.
echo The helper tools the map needs could not be installed.
echo Check your internet connection, then double-click Setup Map again.
echo.
pause
exit /b 1

:no_python
echo Python 3 is required to set up the map.
echo.
echo Opening the download page now. When installing, tick the box
echo "Add python.exe to PATH", then double-click Setup Map again.
start "" https://www.python.org/downloads/
echo.
pause
exit /b 1
