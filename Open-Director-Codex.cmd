@echo off
setlocal
pushd "%~dp0"
python -B agent.py codex
if errorlevel 1 pause
popd
