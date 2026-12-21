# Definitive discriminator: disable ALL OV caching (in-memory + shared + disk).
# If garbage disappears => cache prefill/decode collision is the root cause (PR #30561).
# If garbage persists => the bug is in per-node translation / state feed, not the cache.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
# Force NO cache: unset the disk dir, disable in-memory/shared.
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_COMPILED_MODEL_CACHE_ONLY", $null, "Process")
Set-Item -Path Env:GGML_OPENVINO_DISABLE_CACHE -Value "1"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== NO-CACHE test: ngl=32 CPU, DISABLE_CACHE=1, no cache dir (24 tok) ==="
$t0 = Get-Date
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 32 --no-display-prompt -e > results\bs4_nocache.txt 2> results\bs4_nocache.err
$exit = $LASTEXITCODE
Write-Host ("[exit {0} after {1}s]" -f $exit, [math]::Round(((Get-Date) - $t0).TotalSeconds))
$raw = Get-Content results\bs4_nocache.txt -Raw -Encoding Unicode
if ($raw) { Write-Host "GENERATED: " + ($raw -replace "`r", "").Trim().Substring(0, [Math]::Min(500, $raw.Trim().Length)) }
else { Write-Host "txt vuoto" }
