@echo off
rem ============================================================
rem  Sweep bilanciamento CPU/GPU - qwen3.5:4b Q4_K_M
rem  Backend: OpenVINO. Il device OpenVINO si sceglie con la
rem  variabile d'ambiente GGML_OPENVINO_DEVICE (non con -dev):
rem    GGML_OPENVINO_DEVICE=CPU  -> OPENVINO0 (i7-1185G7)
rem    GGML_OPENVINO_DEVICE=GPU  -> OPENVINO1 (Iris Xe)
rem  Il bilanciamento lo fa --n-gpu-layers N: N layer in GPU,
rem  il resto in CPU (con -dev OPENVINO1,OPENVINO0 entrambi).
rem
rem  4 punti: ngl = 8 / 16 / 24 / 32  (baseline CPU nel probe.bat)
rem  Output: results\balance-4b.txt  + console
rem  Durata: ~15-25 min (il primo punto GPU compila i kernel)
rem ============================================================
cd /d "%~dp0"
set MODEL=models\qwen3.5-4b-q4_k_m.gguf
if not exist "results" mkdir results
if exist "results\balance-4b.txt" del "results\balance-4b.txt"

echo [sweep] CPU/GPU 4B - 4 punti di bilanciamento, ~15-25 min...
rem  (niente punto "solo CPU" e niente Vulkan: la domanda e' qual e'
rem   il miglior offload GPU. Il baseline CPU resta nel probe / nei
rem   numeri Vulkan gia' misurati: Vulkan 4.5 t/s, CPU-Docker 6.6 t/s)

echo. >> "results\balance-4b.txt"
echo === ngl=8  (8 GPU / 24 CPU) === >> "results\balance-4b.txt"
set GGML_OPENVINO_DEVICE=GPU
bin-openvino\llama-bench.exe -m %MODEL% -n 64 -p 512 -r 2 -t 8 -ngl 8 -dev OPENVINO1,OPENVINO0 >> "results\balance-4b.txt" 2>&1

echo. >> "results\balance-4b.txt"
echo === ngl=16 (16 GPU / 16 CPU) === >> "results\balance-4b.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 64 -p 512 -r 2 -t 8 -ngl 16 -dev OPENVINO1,OPENVINO0 >> "results\balance-4b.txt" 2>&1

echo. >> "results\balance-4b.txt"
echo === ngl=24 (24 GPU / 8 CPU) === >> "results\balance-4b.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 64 -p 512 -r 2 -t 8 -ngl 24 -dev OPENVINO1,OPENVINO0 >> "results\balance-4b.txt" 2>&1

echo. >> "results\balance-4b.txt"
echo === ngl=32 (tutto GPU) === >> "results\balance-4b.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 64 -p 512 -r 2 -t 8 -ngl 32 -dev OPENVINO1,OPENVINO0 >> "results\balance-4b.txt" 2>&1

echo.
echo ============================================================
echo  Risultati (tg = generation, pp = prompt processing):
echo ============================================================
type "results\balance-4b.txt"
echo.
echo [fatto] Completo in results\balance-4b.txt
pause
