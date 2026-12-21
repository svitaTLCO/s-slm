# Bisection GDN su OV-CPU - round 2: static (custom op) vs static+decompose (chunked path).
# Chunked path si accende solo con shape statiche (gated_delta_net.cpp:346) => serve FORCE_STATIC.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR -Value "H:\ovcm"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
$n = 24

function Clear-Gdn {
  [Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
  [Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
}
function Run-Case($tag, $extraEnv) {
  Clear-Gdn
  foreach ($kv in $extraEnv) { Set-Item -Path Env:$kv[0] -Value $kv[1] }
  $txt = "results\bs2_$tag.txt"; $err = "results\bs2_$tag.err"
  Write-Host "############## $tag env=$(@($extraEnv | ForEach-Object { $_[0] }) -join ',') ##############"
  $t0 = Get-Date
  & "bin-openvino\llama-cli.exe" -m $model -p $prompt -n $n --temp 0 --top-p 1 --jinja -t 8 `
    --n-gpu-layers 32 > $txt 2> $err
  $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds)
  $raw = Get-Content $txt -Raw -Encoding Unicode
  $gen = ""
  $m = [regex]::Match($raw, "(?s)Write a short haiku about the sea\.\s*\n(.*?)(?:\[ Prompt:|\nExiting|\Z)")
  if ($m.Success) { $gen = ($m.Groups[1].Value -replace "`r","").Trim() }
  $mm = (Select-String -Path $err -Pattern 'dynamic dim value mismatch' -ErrorAction SilentlyContinue | Measure-Object).Count
  $rej = (Select-String -Path $err -Pattern 'not supported|unsupported|REJECT|CONVERSION_CHECK' -ErrorAction SilentlyContinue | Measure-Object).Count
  Write-Host ("  [gen {0}s] mismatch={1} reject={2}" -f $dt, $mm, $rej)
  Write-Host ("  TEXT: {0}" -f $gen)
  Write-Host ""
}

Run-Case "r2_static"  @(@("GGML_OPENVINO_FORCE_STATIC","1"))
Run-Case "r3_decomp"  @(@("GGML_OPENVINO_FORCE_STATIC","1"),@("GGML_OPENVINO_GDN_DECOMPOSE","1"))

Write-Host "=== FATTO ==="
