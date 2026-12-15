@echo off
setlocal
cd /d "%~dp0"
where python >nul || goto failed
where npm.cmd >nul || goto failed
where git >nul || goto failed
if not exist .runtime mkdir .runtime
call npm.cmd install --prefix .runtime --ignore-scripts --no-fund --no-audit --save-exact node-win-x64@24.22.3 @deepseek-ai/dsh@0.3.0-rc.2 playwright@1.66.0 || goto failed
python -B director.py doctor --native || goto failed
python -B -c "import PIL" || echo Film checks require Pillow. See README.md.
echo Ready. No model run was started.
exit /b 0
:failed
echo Setup failed. See README.md for dependencies and recovery.
exit /b 1
