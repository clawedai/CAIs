@echo off
REM Reset script — clears logs, stops services, prepares for clean re-run

echo === Stopping mock services ===
taskkill //FI "WINDOWTITLE eq *mock-slack*" //F 2>nul
taskkill //FI "WINDOWTITLE eq *mock-gmail*" //F 2>nul
taskkill //FI "WINDOWTITLE eq *mock-github*" //F 2>nul

echo === Clearing mock service logs ===
del /Q mock-services\logs\*.log 2>nul
echo Logs cleared.

echo === Clearing results ===
rmdir /S /Q results 2>nul
mkdir results\round-1 2>nul
echo Results cleared.

echo === Done! ===
echo.
echo To re-run the demo:
echo   1. Start mock services (3 terminals):
echo      node mock-services/mock-slack/server.js
echo      node mock-services/mock-gmail/server.js
echo      node mock-services/mock-github/server.js
echo.
echo   2. Start n8n (new terminal):
echo      npx n8n start
echo.
echo   3. After creating admin user and API key:
echo      set N8N_API_KEY=your-key
echo      python init-n8n.py
echo      python -m orchestrator.loop
echo.
pause
