# R4 bis: ngl=1, solo layer 0 (GDN) su OV-CPU. Cache OV gia' compilato -> veloce.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR -Value "H:\ovcm"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
[Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
Write-Host "=== R4-bis ngl=1 (solo layer 0 GDN su OV, cache caldo) ==="
$t0 = Get-Date
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --n-gpu-layers 1 > results\bs4_r4b.txt 2> results\bs4_r4b.err
$exit = $LASTEXITCODE
Write-Host ("[exit {0} after {1}s]" -f $exit, [math]::Round(((Get-Date) - $t0).TotalSeconds))
# estrai il testo generato
$raw = Get-Content results\bs4_r4b.txt -Raw -Encoding Unicode
if ($raw) {
  $m = [regex]::Match($raw, "(?s)Write a short haiku about the sea\.\s*\n(.*?)(?:\n Prompt:|\nExiting|\Z)")
  if ($m.Success) { Write-Host ("GENERATED: " + ($m.Groups[1].Value -replace "`r", "").Trim()) }
  else { Write-Host "TESTO RAW: " + $raw.Substring(0, [Math]::Min(400, $raw.Length)) }
} else { Write-Host "txt vuoto" }
