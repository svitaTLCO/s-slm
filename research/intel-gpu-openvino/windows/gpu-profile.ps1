param([string]$Device="GPU",[string]$Tag="prof",[int]$N=48,[string[]]$Env=@(),[string]$Model="models\qwen3.5-4b-q4_k_m.gguf")
Set-Location "C:\Progetti\llama-server-iris"
Get-ChildItem Env:GGML_OPENVINO_* | ForEach-Object { Remove-Item ("Env:" + $_.Name) }
$env:GGML_OPENVINO_DEVICE = $Device; $env:GGML_OPENVINO_PROFILING = "1"
if (Test-Path "H:\ovcm") { $env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR = "H:\ovcm" }
foreach ($kv in $Env) { $k, $v = $kv -split "=", 2; Set-Item -Path ("Env:" + $k) -Value $v }
$name = "prof_{0}_{1}" -f $Device.ToLower(), $Tag
$t0 = Get-Date
$null | & "bin-openvino\llama-cli.exe" -m $Model -p "Write a short haiku about the sea." -n $N --temp 0 --top-p 1 --jinja -t 8 --n-gpu-layers 33 -lv 4 > "results\$name.txt" 2> "results\$name.err"
"[{0}] exit {1} after {2}s" -f $name, $LASTEXITCODE, [math]::Round(((Get-Date) - $t0).TotalSeconds)
