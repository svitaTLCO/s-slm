$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
Write-Host "GGML_OPENVINO_DEVICE = $env:GGML_OPENVINO_DEVICE"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== CLI OV-CPU ngl 32 -lv 4 (INFO) ==="
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 16 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 32 -lv 4 > results\abE-cli-ovl32-lv4.txt 2> results\abE-cli-ovl32-lv4.err
Write-Host "done"
