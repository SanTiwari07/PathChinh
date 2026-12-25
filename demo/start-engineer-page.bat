@echo off
title PathChinh hub
cd /d "%~dp0.."
set "HUB=demo\pathchinh.exe"
if not exist "%HUB%" set "HUB=target\release\pathchinh.exe"
if not exist "%HUB%" (
  echo The PathChinh program was not found.
  echo From the ZIP: extract the whole ZIP first, then run this file again.
  echo From GitHub: run "cargo build --release" in the main folder first.
  pause
  exit /b 1
)
echo PathChinh hub
echo Open the engineer link below, then add the files in demo\sample-rides.
echo Close this window to stop.
echo.
"%HUB%" serve
pause
