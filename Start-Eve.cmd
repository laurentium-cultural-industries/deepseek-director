@echo off
setlocal
cd /d "%~dp0"
if not defined DEEPSEEK_API_KEY (
  echo Set DEEPSEEK_API_KEY in the environment of this terminal before launching Eve.
  pause
  exit /b 1
)
set "EVE_BASE_URL=http://127.0.0.1:49183"
set "EVE_BEARER_TOKEN="
set "DIRECTOR_EVE_MCP_URL=http://127.0.0.1:49183/eve/v1/mcp"
node full\start.mjs
if errorlevel 1 pause
