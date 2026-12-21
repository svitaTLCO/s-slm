@echo off
rem ============================================================
rem  PROBE - 5 config brevi per validare la syntax OpenVINO
rem  (ngl=16, 2 rip: ~10-15 min; il primo punto GPU compila
rem   i kernel per l'iGPU e puo' richiedere alcuni minuti)
rem
rem  Dispositivi (dall'output --list-devices):
rem    OPENVINO0 = CPU  (i7-1185G7)
rem    OPENVINO1 = GPU  (Intel Iris Xe iGPU)
rem  Il device OpenVINO si sceglie con la env var
rem    GGML_OPENVINO_DEVICE = CPU | GPU   (non con -dev)
rem  -dev elenca i backend/dispositivi da usare per lo split.
rem
rem  Punti:
rem   [1] ancora CPU pura ggml   : nessun -dev, ngl=0
rem   [2] OpenVINO-CPU completo  : env CPU,  -dev OPENVINO0, ngl=32
rem   [3] OpenVINO-GPU completo  : env GPU,  -dev OPENVINO1, ngl=32
rem   [4] meta GPU (solo GPU)    : env GPU,  -dev OPENVINO1,  ngl=16
rem   [5] meta GPU (split G+C)   : env GPU,  -dev OPENVINO1,OPENVINO0, ngl=16
rem
rem  Output: results\probe.txt  + console
rem ============================================================
cd /d "%~dp0"
set MODEL=models\qwen3.5-4b-q4_k_m.gguf
if not exist "results" mkdir results
if exist "results\probe.txt" del "results\probe.txt"

echo [probe] 5 config brevi, ~10-15 min...

echo. >> "results\probe.txt"
echo === [1] ancora CPU pura ggml (ngl=0) === >> "results\probe.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 16 -p 64 -r 2 -t 8 -ngl 0 >> "results\probe.txt" 2>&1

echo. >> "results\probe.txt"
echo === [2] OpenVINO-CPU completo (ngl=32) === >> "results\probe.txt"
set "GGML_OPENVINO_DEVICE=CPU"
bin-openvino\llama-bench.exe -m %MODEL% -n 16 -p 64 -r 2 -t 8 -ngl 32 -dev OPENVINO0 >> "results\probe.txt" 2>&1

echo. >> "results\probe.txt"
echo === [3] OpenVINO-GPU completo (ngl=32) === >> "results\probe.txt"
set "GGML_OPENVINO_DEVICE=GPU"
bin-openvino\llama-bench.exe -m %MODEL% -n 16 -p 64 -r 2 -t 8 -ngl 32 -dev OPENVINO1 >> "results\probe.txt" 2>&1

echo. >> "results\probe.txt"
echo === [4] meta GPU, solo GPU (ngl=16) === >> "results\probe.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 16 -p 64 -r 2 -t 8 -ngl 16 -dev OPENVINO1 >> "results\probe.txt" 2>&1

echo. >> "results\probe.txt"
echo === [5] meta GPU, split GPU+CPU (ngl=16) === >> "results\probe.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 16 -p 64 -r 2 -t 8 -ngl 16 -dev OPENVINO1,OPENVINO0 >> "results\probe.txt" 2>&1

echo.
echo ============================================================
echo  Risultati probe (tg = generation, pp = prompt):
echo ============================================================
type "results\probe.txt"
echo.
echo [fatto] results\probe.txt - dimmi quando hai finito qui
pause
