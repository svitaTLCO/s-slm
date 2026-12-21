# qwen3.5 ALL-CPU (nogl=0, nessuna OV): separa "modello/template/ggml-graph" da "OV-GDN".
# Clean => il modello e' sano; bug specifico OV-GDN (kernel o feed su OpenVINO).
# Garbage => bug nel builder ggml (qwen35.cpp / delta-net-base), non nel backend OV.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
# Nessuna variabile OV: il backend CPU ggml fa tutto.
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_DEVICE", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_DISABLE_CACHE", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_DISABLE_PAGED_GDN", $null, "Process")
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== qwen3.5 ngl=0 ALL-CPU (no OV) (24 tok) ==="
$t0 = Get-Date
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 0 --no-display-prompt -e > results\bs4_allcpu.txt 2> results\bs4_allcpu.err
$exit = $LASTEXITCODE
Write-Host ("[exit {0} after {1}s]" -f $exit, [math]::Round(((Get-Date) - $t0).TotalSeconds))
$raw = Get-Content results\bs4_allcpu.txt -Raw -Encoding Unicode
if ($raw) { Write-Host "GENERATED: " + ($raw -replace "`r", "").Trim().Substring(0, [Math]::Min(600, $raw.Trim().Length)) }
else { Write-Host "txt vuoto" }
