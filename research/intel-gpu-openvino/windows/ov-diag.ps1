# Root-cause OpenVINO GPU: cattura i log COMPLETI del server (device enum,
# placement, warning "not supported -> fallback", errori copia pesi) + 1 generazione
# minima per triggerare errori runtime.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$exe   = "bin-openvino\llama-server.exe"
$port  = 8006

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { Write-Host "[wait] server Uscito code $($p.ExitCode)"; return $false }
    try { $r = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2; return $true }
    catch { Start-Sleep -Seconds 2 }
  }
  Write-Host "[wait] timeout readiness"; return $false
}

function Run-Case($label, $device, $ngl, $readyTimeout) {
  $log  = "results\ovdiag-$label.log"
  $err  = "results\ovdiag-$label.err"
  Write-Host ("################## {0}  (device={1}, ngl={2}) ##################" -f $label, $device, $ngl)
  if ($device) { Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value $device }
  else { Remove-Item Env:GGML_OPENVINO_DEVICE -ErrorAction SilentlyContinue }
  $a = @("--model", $model, "--host", "127.0.0.1", "--port", "$port",
         "--n-gpu-layers", "$ngl", "--jinja", "--ctx-size", "2048")
  $p = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden `
         -RedirectStandardOutput $log -RedirectStandardError $err
  $ready = Wait-Ready $p $readyTimeout
  if ($ready) {
    try {
      $body = @{ model = "x"; messages = @(@{ role="user"; content="hi" });
                 max_tokens = 8; temperature = 0
                 chat_template_kwargs = @{ enable_thinking = $false } }
      $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
               -Body ($body | ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 180
      $t = $resp.timings
      Write-Host ("[gen] {0} tok a {1} t/s, text={2}" -f $t.predicted_n, $t.predicted_per_second, $resp.choices[0].message.content)
    } catch {
      Write-Host ("[gen] ERRORE: " + $_.Exception.Message)
    }
  }
  if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
  Start-Sleep -Seconds 2
  Write-Host ("----- LOG  {0} -----" -f $label)
  if (Test-Path $log) { Get-Content $log } else { Write-Host "(log assente)" }
  Write-Host ("----- ERR  {0} -----" -f $label)
  if (Test-Path $err) { Get-Content $err } else { Write-Host "(err assente)" }
  Write-Host ""
}

# 1) GPU completo: il caso da root-cause
Run-Case "gpu32" "GPU" 32 240
# 2) CPU (baseline OpenVINO, per confrontare il log e confermare che CPU funziona)
Run-Case "cpu0"  "CPU" 0  240

Write-Host "=== FATTO ==="
