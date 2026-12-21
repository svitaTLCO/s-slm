# Phase A: conferma diagnosi. Esegue qwen3.5 su OpenVINO-GPU con
# GGML_OPENVINO_LOG_SUPPORTS_OP=2 -> loggia quali op il backend accetta sulla
# GPU vs rigetta (fallback CPU). Distingue "GDN in GPU ma numeri sbagliati"
# da "GDN spalmato a CPU". Output: results\ovsup-gpu32.log / .err
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$exe   = "bin-openvino\llama-server.exe"
$port  = 8009
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "GPU"
Set-Item -Path Env:GGML_OPENVINO_LOG_SUPPORTS_OP -Value "2"

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { Write-Host "[wait] uscito code=$($p.ExitCode)"; return $false }
    try { Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2 | Out-Null; return $true }
    catch { Start-Sleep -Seconds 2 }
  }
  Write-Host "[wait] timeout"; return $false
}

$log="results\ovsup-gpu32.log"; $err="results\ovsup-gpu32.err"
Write-Host "################## qwen3.5 GPU + SUPPORTS_OP=2 ##################"
$a = @("--model",$model,"--host","127.0.0.1","--port",$port,
       "--n-gpu-layers","32","--jinja","--ctx-size","2048")
$p = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden `
       -RedirectStandardOutput $log -RedirectStandardError $err
$ok = Wait-Ready $p 240
if ($ok) {
  try {
    $body = @{ model="x"; messages=@(@{role="user";content="Write a short haiku about the sea."});
               max_tokens=32; temperature=0; chat_template_kwargs=@{enable_thinking=$false} }
    $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
             -Body ($body|ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 240
    $t=$resp.timings
    Write-Host ("[gen] {0} tok a {1} t/s" -f $t.predicted_n,[math]::Round($t.predicted_per_second,2))
    Write-Host ("[text] "+$resp.choices[0].message.content)
  } catch { Write-Host ("[gen] ERRORE: "+$_.Exception.Message) }
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Start-Sleep -Seconds 3
Write-Host "=== FATTO ==="
