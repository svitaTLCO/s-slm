@echo off
rem Esegue l'A/B test: serve che start-server.bat sia gia' in esecuzione.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-test.ps1"
echo.
pause
