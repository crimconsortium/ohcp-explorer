@echo off
setlocal
cd /d "%~dp0"
title Explorer
if exist ".venv\Scripts\explorer.exe" goto ready
echo First-time setup. This needs an internet connection and takes a few minutes.
set "PY="
where py >nul 2>nul && py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul && set "PY=python"
if not defined PY (echo Python 3.11 or later is needed. Get it from https://www.python.org/downloads/ and open this file again. & pause & exit /b 1)
%PY% -m venv .venv
if errorlevel 1 goto failed
:ready
".venv\Scripts\python.exe" -c "import explorer, fastapi, uvicorn" >nul 2>nul
if not errorlevel 1 goto installed
".venv\Scripts\python.exe" -m pip --version >nul 2>nul || ".venv\Scripts\python.exe" -m ensurepip >nul
".venv\Scripts\python.exe" -m pip install -q -e .
if errorlevel 1 goto failed
:installed
if exist "data\ohcp\ohcp.sqlite3" goto open
echo Downloading the transcripts and building the database.
".venv\Scripts\explorer.exe" fetch
if errorlevel 1 goto failed
".venv\Scripts\explorer.exe" build
if errorlevel 1 goto failed
:open
".venv\Scripts\explorer.exe" app %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo Something went wrong. The message above says what.
pause
exit /b 1
