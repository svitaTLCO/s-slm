@echo off
rem ============================================================
rem  PROBE - bilanciamento CPU/GPU (3 punti, breve)
rem  qwen3.5:4b Q4_K_M - backend OpenVINO -> Iris Xe
rem
rem  Come funziona il bilanciamento (verificato su questo build):
rem    - il device OpenVINO si sceglie con la env var
rem        GGML_OPENVINO_DEVICE=GPU   (OPENVINO1 = Iris Xe)
rem    - --n-gpu-layers N mette N layer in GPU, il resto in CPU
rem      (il "resto in CPU" usa il backend ggml-CPU, affidabile)
rem  => ngl=0  tutto CPU  |  ngl=16  meta/meta  |  ngl=32  tutto GPU
rem
rem  Breve (-n 8 -p 32, 1 rip) per non impapparsi.
rem  Output: results\probe2.txt  + console.  ~5-15 min.
rem ============================================================
cd /d "%~dp0"
set MODEL=models\qwen3.5-4b-q4_k_m.gguf
if not exist "results" mkdir results
if exist "results\probe2.txt" del "results\probe2.txt"

echo [probe2] 3 punti CPU/GPU, ~5-15 min...

rem --- OpenVINO agganciato alla GPU (Iris Xe) per tutti i punti ---
set "GGML_OPENVINO_DEVICE=GPU"

echo. >> "results\probe2.txt"
echo === [1] ngl=0  (tutto CPU, baseline) === >> "results\probe2.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 8 -p 32 -r 1 -t 8 -ngl 0 >> "results\probe2.txt" 2>&1

echo. >> "results\probe2.txt"
echo === [2] ngl=16 (16 GPU / 16 CPU, bilanciamento) === >> "results\probe2.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 8 -p 32 -r 1 -t 8 -ngl 16 >> "results\probe2.txt" 2>&1

echo. >> "results\probe2.txt"
echo === [3] ngl=32 (tutto GPU, massimizzato) === >> "results\probe2.txt"
bin-openvino\llama-bench.exe -m %MODEL% -n 8 -p 32 -r 1 -t 8 -ngl 32 >> "results\probe2.txt" 2>&1

echo.
echo ============================================================
echo  Risultati (tg = generation, pp = prompt):
echo ============================================================
type "results\probe2.txt"
echo.
echo [fatto] results\probe2.txt - dimmi quando hai finito qui
pause
