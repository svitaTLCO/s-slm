# Confine: CLI OV-CPU con --n-gpu-layers 32 (tutte le layer sull'OV CPU).
# Se garbage -> conferma che il bug e' nel backend OV quando offloada le layer GDN.
# Se pulito  -> il problema e' specificamente il server / un'altra cosa.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== CLI OV-CPU n-gpu-layers 32 ==="
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 32 --parallel 1 --no-kv-unified > results\abC-cli-ovl32.txt 2> results\abC-cli-ovl32.err
Write-Host "mismatch: " + (Select-String -Path "results\abC-cli-ovl32.err" -Pattern 'dynamic dim value mismatch' | Measure-Object).Count
Write-Host "=== done ==="
