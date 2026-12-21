# Repro minimo server-like in CLI: n-gpu-layers 32 su OV-CPU.
# + LOG_SUPPORTS_OP=2 (per-call ACCEPT/REJECT) per vedere se GDN e' accettato sul plugin CPU.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
Set-Item -Path Env:GGML_OPENVINO_LOG_SUPPORTS_OP -Value "2"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== CLI OV-CPU n-gpu-layers 32 + LOG_SUPPORTS_OP=2 ==="
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 32 > results\abD-cli-ovl32.txt 2> results\abD-cli-ovl32.err
Write-Host "mismatch: " + (Select-String -Path "results\abD-cli-ovl32.err" -Pattern 'dynamic dim value mismatch' | Measure-Object).Count
Write-Host "=== done ==="
