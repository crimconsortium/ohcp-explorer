@echo off
setlocal
cd /d "%~dp0"
set "BOX=data\ohcp\class\review-1"
if not exist ".venv\Scripts\explorer.exe" (echo The tool is not set up in this folder yet. See README.md. & pause & exit /b 1)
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
".venv\Scripts\explorer.exe" class read
if errorlevel 1 (pause & exit /b 1)
if "%~1"=="read" exit /b 0
start "" "%BOX%"
pause
exit /b 0
:adopt
set "WHO="
set /p "WHO=Your name, as the person approving: "
".venv\Scripts\explorer.exe" class adopt --by "%WHO%"
if errorlevel 1 (pause & exit /b 1)
".venv\Scripts\explorer.exe" build
pause
