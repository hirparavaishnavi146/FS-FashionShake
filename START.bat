@echo off
title Fashion Shake
cd /d "%~dp0"

if not exist package.json goto not_extracted
where node >nul 2>nul
if errorlevel 1 goto no_node
python -c "import sys; sys.exit(sys.version_info[0] != 3)" >nul 2>nul
if errorlevel 1 goto no_python

if exist node_modules\.bin\vite.cmd goto start
echo Getting things ready. The first time takes a few minutes. Please wait...
call npm install
if errorlevel 1 goto failed

:start
echo.
echo The shop will open in your browser. Keep this window open.
echo.
call npm run dev -- --open
goto end

:not_extracted
echo Please extract the ZIP first: right-click it and choose "Extract All".
echo Then open START.bat from the new folder.
goto end

:no_node
echo Node.js is missing. Install it from https://nodejs.org and open START.bat again.
goto end

:no_python
echo Python is missing. Install it from https://www.python.org/downloads/
echo Tick "Add python.exe to PATH" while installing, then open START.bat again.
goto end

:failed
echo Something went wrong. Send a screenshot of this window to Claude.

:end
echo.
pause
