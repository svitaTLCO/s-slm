@echo off
rem Ferma il server llama.cpp se in esecuzione.
taskkill /f /im llama-server.exe >nul 2>&1
if errorlevel 1 (
    echo [stop] Server non in esecuzione.
) else (
    echo [stop] Server fermato.
)
timeout /t 1 >nul
