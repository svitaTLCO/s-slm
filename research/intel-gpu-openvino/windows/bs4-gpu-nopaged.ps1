# Decisive GPU test: disable PagedGDN (PR #34158 in-place cache) -> plain GatedDeltaNet on GPU.
# Uses the STOCK bin-openvino binary (no rebuild). Single-stream to keep FA on GPU.
# If garbage disappears => the paged in-place update is the GPU bug.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR -Value "H:\ovcm"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "GPU"
Set-Item -Path Env:GGML_OPENVINO_DISABLE_PAGED_GDN -Value "1"
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== GPU ngl=32 + DISABLE_PAGED_GDN=1 (non-interactive, 24 tok) ==="
$t0 = Get-Date
# Non-interactive: -p + -n + --no-display-prompt + -e (exit after). Avoids chat-mode buffering.
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 32 --no-display-prompt -e > results\bs4_gpu_nopaged.txt 2> results\bs4_gpu_nopaged.err
$exit = $LASTEXITCODE
Write-Host ("[exit {0} after {1}s]" -f $exit, [math]::Round(((Get-Date) - $t0).TotalSeconds))
$raw = Get-Content results\bs4_gpu_nopaged.txt -Raw -Encoding Unicode
if ($raw) { Write-Host "GENERATED: " + ($raw -replace "`r", "").Trim().Substring(0, [Math]::Min(600, $raw.Trim().Length)) }
else { Write-Host "txt vuoto" }
