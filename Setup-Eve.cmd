@echo off
setlocal
cd /d "%~dp0"
python -B eve_install.py || goto failed
node ui\build.mjs || goto failed
node full\prepare.mjs --install || goto failed
node full\build.mjs || goto failed
node full\browser.mjs || goto failed
echo Open-Director.cmd is ready.
exit /b 0
:failed
echo Check INSTALL.md and the error above.
exit /b 1
