# R4-bis v3: ngl=1, solo layer 0 (GDN) su OV-CPU, non-interactive. Cache OV caldo.
# Verdict: clean => multi-layer/state-accumulation suspect; garbage => single-layer GDN bug.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR -Value "H:\ovcm"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
$ErrorActionPreference = "Continue"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== R4-bis ngl=1 (solo layer 0 GDN su OV, cache caldo, NON-INTERACTIVO) ==="
$t0 = Get-Date
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 1 --no-display-prompt -e > results\bs4_r4b3.txt 2> results\bs4_r4b3.err
$exit = $LASTEXITCODE
Write-Host ("[exit {0} after {1}s]" -f $exit, [math]::Round(((Get-Date) - $t0).TotalSeconds))
$raw = Get-Content results\bs4_r4b3.txt -Raw -Encoding Unicode
if ($raw) { Write-Host "GENERATED: " + ($raw -replace "`r", "").Trim().Substring(0, [Math]::Min(600, $raw.Trim().Length)) }
else { Write-Host "txt vuoto" }
