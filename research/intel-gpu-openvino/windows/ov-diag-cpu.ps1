# Diagnostica decisiva: su OV-CPU single-stream (qwen3.5, garbage),
# (a) GDN e' ACCEPTED su CPU o REJECTED (fallback ggml nativo)? -> LOG_SUPPORTS_OP=1 (summary a chiusura)
# (b) dump completo dei dim dinamici sul percorso CPU reale -> DEBUG_DYNAMIC_DIMS=1
# Stessi flag single-stream che producono il garbage (parallel 1, no-kv-unified, device CPU).
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$exe   = "bin-openvino\llama-server.exe"
$port  = 8014
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
Set-Item -Path Env:GGML_OPENVINO_LOG_SUPPORTS_OP -Value "1"
Set-Item -Path Env:GGML_OPENVINO_DEBUG_DYNAMIC_DIMS -Value "1"

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { Write-Host "[wait] exited code=$($p.ExitCode)"; return $false }
    try { Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2 | Out-Null; return $true }
    catch { Start-Sleep -Seconds 2 }
  }
  Write-Host "[wait] timeout"; return $false
}

$log="results\ovdiag-cpu.log"; $err="results\ovdiag-cpu.err"
Write-Host "################## qwen3.5 CPU single-stream + LOG_SUPPORTS_OP=1 + DEBUG_DYNAMIC_DIMS ##################"
$a = @("--model",$model,"--host","127.0.0.1","--port",$port,
       "--n-gpu-layers","32","--jinja","--ctx-size","512",
       "--parallel","1","--no-kv-unified")
$p = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden `
       -RedirectStandardOutput $log -RedirectStandardError $err
$ok = Wait-Ready $p 300
if ($ok) {
  try {
    $body = @{ model="x"; messages=@(@{role="user";content="Write a short haiku about the sea."});
               max_tokens=8; temperature=0; chat_template_kwargs=@{enable_thinking=$false} }
    $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
             -Body ($body|ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 600
    $t=$resp.timings
    Write-Host ("[gen {0} tok @ {1} t/s] " -f $t.predicted_n, [math]::Round($t.predicted_per_second,2))
    Write-Host ("[text] " + $resp.choices[0].message.content)
  } catch { Write-Host ("[gen] ERRORE: " + $_.Exception.Message) }
} else {
  Write-Host "[serve] non pronto; tail log:"
  if (Test-Path $log) { Get-Content $log -Tail 15 }
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Start-Sleep -Seconds 3
Write-Host "=== SUMMARY supports-op (GDN accepted/rejected su CPU?) ==="
Select-String -Path $err -Pattern 'op kind\(s\) accepted|REJECTED|accepted, ' -ErrorAction SilentlyContinue | ForEach-Object { $_.Line }
Write-Host "=== ops unsupported (se GDN va su CPU nativo) ==="
Select-String -Path $err -Pattern 'unsupported' -ErrorAction SilentlyContinue | Select-Object -First 15 | ForEach-Object { $_.Line }
Write-Host "=== mismatch count ==="
(Select-String -Path $err -Pattern 'dynamic dim value mismatch' -ErrorAction SilentlyContinue | Measure-Object).Count
Write-Host "=== FATTO ==="
