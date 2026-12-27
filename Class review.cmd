@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\explorer.exe" (echo The tool is not set up in this folder yet. See README.md. & pause & exit /b 1)
set "WORK=review-1"
if not "%~2"=="" set "WORK=%~2"
if "%~1"=="read" goto ready
echo.
echo  1  Checking speakers, sensitive passages and names (review-1)
echo  2  Judging search results (review-2)
echo.
choice /c 12 /n /m "Which assignment? Press 1 or 2: "
if errorlevel 2 set "WORK=review-2"
:ready
set "BOX=data\ohcp\class\%WORK%"
if "%~1"=="read" goto read
echo.
echo  1  Open the folder where student files go
echo  2  Read the student files and show the results
echo  3  Record the answers marked "yes" in decisions.csv
echo.
choice /c 123 /n /m "Press 1, 2 or 3: "
if errorlevel 3 goto adopt
if errorlevel 2 goto read
if not exist "%BOX%\returns" mkdir "%BOX%\returns"
start "" "%BOX%\returns"
exit /b 0
:read
".venv\Scripts\explorer.exe" class read --name %WORK%
if errorlevel 1 (pause & exit /b 1)
if "%~1"=="read" exit /b 0
start "" "%BOX%"
pause
exit /b 0
:adopt
set "WHO="
set /p "WHO=Your name, as the person approving: "
".venv\Scripts\explorer.exe" class adopt --name %WORK% --by "%WHO%"
if errorlevel 1 (pause & exit /b 1)
".venv\Scripts\explorer.exe" build
pause
