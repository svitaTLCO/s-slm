# ngl=1 (solo layer 0 GDN su OV-CPU), cache DISABILITATO (esclude la variabile cache).
# Clean => il bug richiede piu' layer GDN / accumulo di stato (multi-layer).
# Garbage => un singolo layer GDN e' tradotto/compilato male su OV (conversion fresh).
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_COMPILED_MODEL_CACHE_ONLY", $null, "Process")
Set-Item -Path Env:GGML_OPENVINO_DISABLE_CACHE -Value "1"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== ngl=1 (solo layer 0 GDN su OV-CPU) + DISABLE_CACHE=1 (24 tok) ==="
$t0 = Get-Date
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 1 --no-display-prompt -e > results\bs4_1layer_nocache.txt 2> results\bs4_1layer_nocache.err
$exit = $LASTEXITCODE
Write-Host ("[exit {0} after {1}s]" -f $exit, [math]::Round(((Get-Date) - $t0).TotalSeconds))
$raw = Get-Content results\bs4_1layer_nocache.txt -Raw -Encoding Unicode
if ($raw) { Write-Host "GENERATED: " + ($raw -replace "`r", "").Trim().Substring(0, [Math]::Min(600, $raw.Trim().Length)) }
else { Write-Host "txt vuoto" }
Write-Host "=== err (warn/GDN/mismatch) ==="
Get-Content results\bs4_1layer_nocache.err -Encoding Unicode | Select-String -Pattern 'warn|error|GDN|gated|mismatch' | Select-Object -First 12 | ForEach-Object { $_.Line }
