# R4: ngl=1 -> solo la layer 0 (GDN) su OV-CPU. Separa bug GDN-single-layer da accumulo multi-layer.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR -Value "H:\ovcm"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== R4 ngl=1 (solo layer 0 GDN su OV) verbose ==="
$t0 = Get-Date
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 1 -lv 4 > results\bs4_r4.txt 2> results\bs4_r4.err
Write-Host ("[exit {0} after {1}s]" -f $LASTEXITCODE, [math]::Round(((Get-Date) - $t0).TotalSeconds))
