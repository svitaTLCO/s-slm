@echo off
rem ============================================================
rem  llama.cpp server (Vulkan / Intel Iris Xe) - qwen3.5:4b Q4_K_M
rem  Server su http://127.0.0.1:8005  (solo loopback, niente API key)
rem
rem  Uso:  start-server.bat   (lascia la finestra aperta)
rem  Stop: stop-server.bat    (oppure CTRL+C qui)
rem ============================================================
cd /d "%~dp0"

if not exist "bin\llama-server.exe" (
    echo [errore] bin\llama-server.exe non presente.
    pause
    exit /b 1
)
if not exist "models\qwen3.5-4b-q4_k_m.gguf" (
    echo [errore] models\qwen3.5-4b-q4_k_m.gguf non presente.
    pause
    exit /b 1
)

echo.
echo [start] Avvio: http://127.0.0.1:8005  (Vulkan, tutti i layer in GPU se la VRAM lo consente)
echo [start] SmartScreen: se compare "Windows ha protetto il PC", More info - Run anyway.
echo [start] Verifica nelle prime righe: "vulkan" e "offloaded ... layers to GPU".
echo.

bin\llama-server.exe ^
    --model "models\qwen3.5-4b-q4_k_m.gguf" ^
    --host 127.0.0.1 --port 8005 ^
    --n-gpu-layers 999 ^
    --ctx-size 32768 ^
    --jinja

pause
