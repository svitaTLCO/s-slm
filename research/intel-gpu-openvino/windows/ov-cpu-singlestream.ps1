# Split decisivo (senza build): qwen3.5 su OpenVINO-CPU single-stream.
# -no-kv-unified -> niente KV rows (come nel test GPU single-stream).
# Se CPU e' ANCHE garbage -> bug nel translator dell'architettura (conv/GDN),
#   device-indipendente -> lo sistemiamo nel codice del fork.
# Se CPU e' PULITO -> bug di accuratezza del kernel iGPU -> serve una fix GPU-side.
# Nota: OpenVINO-CPU multi-stream era andato in stall/hang prima; qui single-stream.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$exe   = "bin-openvino\llama-server.exe"
$port  = 8012
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { Write-Host "[wait] exited code=$($p.ExitCode)"; return $false }
    try { Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2 | Out-Null; return $true }
    catch { Start-Sleep -Seconds 2 }
  }
  Write-Host "[wait] timeout"; return $false
}

$log="results\ovcpuss-gpu.log"; $err="results\ovcpuss-cpu.err"
Write-Host "################## qwen3.5 CPU single-stream (-no-kvu, parallel 1) ##################"
$a = @("--model",$model,"--host","127.0.0.1","--port",$port,
       "--n-gpu-layers","32","--jinja","--ctx-size","2048",
       "--parallel","1","--no-kv-unified")
$p = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden `
       -RedirectStandardOutput $log -RedirectStandardError $err
$ok = Wait-Ready $p 300
if ($ok) {
  try {
    $body = @{ model="x"; messages=@(@{role="user";content="Write a short haiku about the sea."});
               max_tokens=32; temperature=0; chat_template_kwargs=@{enable_thinking=$false} }
    $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
             -Body ($body|ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 900
    $t=$resp.timings
    Write-Host ("[gen {0} tok @ {1} t/s] " -f $t.predicted_n, [math]::Round($t.predicted_per_second,2))
    Write-Host ("[text] " + $resp.choices[0].message.content)
  } catch { Write-Host ("[gen] ERRORE: " + $_.Exception.Message) }
} else {
  Write-Host "[serve] non e' diventato pronto (stall?); ultimo pezzo del log:"
  if (Test-Path $log) { Get-Content $log -Tail 20 }
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Start-Sleep -Seconds 3
Write-Host "=== warnings chiave nel .err ==="
Write-Host ("FA-KV-rows reject: " + (Select-String -Path $err -Pattern 'Flash Attention over K/V rows' -ErrorAction SilentlyContinue | Measure-Object).Count)
Write-Host ("dynamic-dim mismatch: " + (Select-String -Path $err -Pattern 'dynamic dim value mismatch' -ErrorAction SilentlyContinue | Measure-Object).Count)
Write-Host "=== FATTO ==="
