$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR -Value "H:\ovcm"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
Set-Item -Path Env:GGML_OPENVINO_FORCE_STATIC -Value "1"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== R2 FORCE_STATIC verbose ==="
$t0 = Get-Date
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 16 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 32 -lv 4 > results\bs2_r2v.txt 2> results\bs2_r2v.err
Write-Host ("[exit {0} after {1}s]" -f $LASTEXITCODE, [math]::Round(((Get-Date) - $t0).TotalSeconds))
