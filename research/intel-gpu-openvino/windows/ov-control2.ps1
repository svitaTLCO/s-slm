# Re-run CONTROL model (llama3.2 3B, classic attention) on OpenVINO GPU
# under CLEAN RAM (46 GB free, era 8 GB quando c'era stato l'OOM).
# Se ora funziona -> l'OOM era pressione di memoria, non un bug del plugin.
# Se fallisce ancora con OOM -> bug reale del plugin GPU.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\llama3.2-3b-instruct-q4_0.gguf"
$exe   = "bin-openvino\llama-server.exe"
$port  = 8008

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { Write-Host "[wait] server uscito code=$($p.ExitCode)"; return $false }
    try { Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2 | Out-Null; return $true }
    catch { Start-Sleep -Seconds 2 }
  }
  Write-Host "[wait] timeout"; return $false
}

$log = "results\ovctrl2-gpu.log"; $err = "results\ovctrl2-gpu.err"
Write-Host "################## llama3.2 GPU (RAM libera) ##################"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "GPU"
$a = @("--model", $model, "--host", "127.0.0.1", "--port", "$port",
       "--n-gpu-layers", "28", "--jinja", "--ctx-size", "2048")
$p = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden `
       -RedirectStandardOutput $log -RedirectStandardError $err
$ok = Wait-Ready $p 240
if ($ok) {
  try {
    $body = @{ model="x"; messages=@(@{role="user";content="Write a short haiku about the sea."});
               max_tokens=40; temperature=0
               chat_template_kwargs=@{enable_thinking=$false} }
    $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
             -Body ($body | ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 240
    $t=$resp.timings
    Write-Host ("[gen] {0} tok a {1} t/s" -f $t.predicted_n, [math]::Round($t.predicted_per_second,2))
    Write-Host ("[text] " + $resp.choices[0].message.content)
  } catch { Write-Host ("[gen] ERRORE: " + $_.Exception.Message) }
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Start-Sleep -Seconds 2
Write-Host "----- righe decisive (OOM / fallback / timing) -----"
if (Test-Path $err) { Get-Content $err | Where-Object { $_ -match 'out of memory|Allocation|LLVM|flash attention|dynamic dim|assigned to device|print_timing|not supported|error' } | Select-Object -First 30 }
else { Write-Host "(err assente)" }
Write-Host "=== FATTO ==="
