@echo off
setlocal
cd /d "%~dp0"
if exist ".creative\ui\index.html" (
  start "" "%CD%\.creative\ui\index.html"
  exit /b 0
)
if exist "..\Director-Workbench.html" (
  start "" "%CD%\..\Director-Workbench.html"
  exit /b 0
)
echo Read GUIDE.md and INSTALL.md to build the workbench.
pause
exit /b 1
