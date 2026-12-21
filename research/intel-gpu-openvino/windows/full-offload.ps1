# Full-offload check: every earlier garbage run was a partial offload (ngl 0, 1 or 32 of 33).
# Same command as ab-cpu.ps1 (the only clean OpenVINO run), with all 33 layers requested
# explicitly and INFO logging so the "offloaded N/33" line is captured.
param([string]$Device = "CPU", [int]$Ngl = 33, [string]$Tag = "")
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value $Device
if (Test-Path "H:\ovcm") { Set-Item -Path Env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR -Value "H:\ovcm" }
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
$name = "full_{0}_ngl{1}{2}" -f $Device.ToLower(), $Ngl, $Tag
Write-Host "=== bin-openvino device=$Device ngl=$Ngl ==="
$t0 = Get-Date
$null | & "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 32 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers $Ngl -lv 4 > "results\$name.txt" 2> "results\$name.err"
Write-Host ("[exit {0} after {1}s]" -f $LASTEXITCODE, [math]::Round(((Get-Date) - $t0).TotalSeconds))
