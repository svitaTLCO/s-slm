# Bisection decisiva GDN su OV-CPU (no rebuild). Ogni run esce pulito per flushare il summary supports-op.
# R1 baseline (dinamico)  R2 FORCE_STATIC  R3 FORCE_STATIC+GDN_DECOMPOSE  R4 ngl=1 (solo layer 0, GDN, dinamico)
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$cache = "H:\ovcm"
if (-not (Test-Path $cache)) { New-Item -ItemType Directory -Path $cache | Out-Null }
Set-Item -Path Env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR -Value $cache
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
Set-Item -Path Env:GGML_OPENVINO_LOG_SUPPORTS_OP -Value "2"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'
$n = 20

function Run-Case($tag, $ngl, $extraEnv) {
  # reset env GDN-specific
  [Environment]::SetEnvironmentVariable("GGML_OPENVINO_FORCE_STATIC", $null, "Process")
  [Environment]::SetEnvironmentVariable("GGML_OPENVINO_GDN_DECOMPOSE", $null, "Process")
  foreach ($kv in $extraEnv) { Set-Item -Path Env:$kv[0] -Value $kv[1] }
  $txt = "results\bs_$tag.txt"; $err = "results\bs_$tag.err"
  Write-Host "############## $tag (ngl=$ngl) env=$(($extraEnv | ForEach-Object { $_[0] }) -join ',') ##############"
  $t0 = Get-Date
  & "bin-openvino\llama-cli.exe" -m $model -p $prompt -n $n --temp 0 --top-p 1 --jinja -t 8 `
    --n-gpu-layers $ngl > $txt 2> $err
  $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds)
  # testo generato: blocco dopo l'ultima riga che contiene '>>' / prima di 'Prompt:'
  $raw = Get-Content $txt -Raw -Encoding Unicode
  $gen = ""
  $m = [regex]::Matches($raw, "(?s)(Write a short haiku about the sea\.\s*\n)(.*?)(\[ Prompt:|\nExiting|\Z)")
  if ($m.Count -ge 1) { $gen = ($m[0].Groups[2].Value -replace "`r","").Trim() }
  $mm = (Select-String -Path $err -Pattern 'dynamic dim value mismatch' | Measure-Object).Count
  $gdn = (Select-String -Path $err -Pattern 'GatedDeltaNet|gated_delta_net|GDN' | Measure-Object).Count
  $rej = (Select-String -Path $err -Pattern 'not supported|unsupported|REJECT' | Measure-Object).Count
  Write-Host ("  [gen {0}s] mismatch={1} gdn-mentions={2} reject-lines={3}" -f $dt, $mm, $gdn, $rej)
  Write-Host ("  TEXT: {0}" -f $gen)
  Write-Host ""
}

Run-Case "r1_dyn"      32 @()
Run-Case "r2_static"   32 @(@("GGML_OPENVINO_FORCE_STATIC","1"))
Run-Case "r3_decomp"   32 @(@("GGML_OPENVINO_FORCE_STATIC","1"),@("GGML_OPENVINO_GDN_DECOMPOSE","1"))
Run-Case "r4_ngl1"     1  @()

Write-Host "=== FATTO ==="
