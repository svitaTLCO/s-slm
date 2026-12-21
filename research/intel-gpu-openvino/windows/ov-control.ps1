# CONTROL test: OpenVINO GPU su Llama 3.2 3B (attenzione classica, niente
# conv/linear/hybrid). Se funziona -> gap specifico dell'arch qwen3.5.
# Se fallisce uguale -> backend GPU rotto in generale su questa macchina.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\llama3.2-3b-instruct-q4_0.gguf"
$exe   = "bin-openvino\llama-server.exe"
$port  = 8007

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { Write-Host "[wait] server uscito code $($p.ExitCode)"; return $false }
    try { $r = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2; return $true }
    catch { Start-Sleep -Seconds 2 }
  }
  Write-Host "[wait] timeout"; return $false
}

function Run-Case($label, $device, $ngl) {
  $log = "results\ovctrl-$label.log"
  $err = "results\ovctrl-$label.err"
  Write-Host "################## $label (device=$device ngl=$ngl) ##################"
  if ($device) { Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value $device }
  else { Remove-Item Env:GGML_OPENVINO_DEVICE -ErrorAction SilentlyContinue }
  $a = @("--model", $model, "--host", "127.0.0.1", "--port", "$port",
         "--n-gpu-layers", "$ngl", "--jinja", "--ctx-size", "2048")
  $p = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden `
         -RedirectStandardOutput $log -RedirectStandardError $err
  $ok = Wait-Ready $p 240
  if ($ok) {
    try {
      $body = @{ model = "x"; messages = @(@{ role="user"; content="Write a short haiku about the sea." });
                 max_tokens = 40; temperature = 0
                 chat_template_kwargs = @{ enable_thinking = $false } }
      $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
               -Body ($body | ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 240
      $t = $resp.timings
      Write-Host ("[gen] {0} tok a {1} t/s" -f $t.predicted_n, [math]::Round($t.predicted_per_second,2))
      Write-Host ("[text] " + $resp.choices[0].message.content)
    } catch {
      Write-Host ("[gen] ERRORE: " + $_.Exception.Message)
    }
  }
  if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
  Start-Sleep -Seconds 2
  Write-Host "----- warning/fallback righe decisive -----"
  if (Test-Path $err) { Get-Content $err | Where-Object { $_ -match 'flash attention|dynamic dim|assigned to device|print_timing|not supported|fallback' } | Select-Object -First 25 }
  Write-Host ""
}

Run-Case "llama32-gpu32" "GPU" 28
Write-Host "=== FATTO ==="
