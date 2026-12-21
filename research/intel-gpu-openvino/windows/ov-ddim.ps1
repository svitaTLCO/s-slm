# Capture the per-node dynamic-dim table (GGML_OPENVINO_DEBUG_DYNAMIC_DIMS=1)
# for qwen3.5 on OpenVINO-GPU. This prints, at graph-compile time, every node's
# shape with the dynamic (token) dim marked '*'. That pins exactly which GDN /
# full-attn nodes fail to resolve the token axis. No build needed.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$exe   = "bin-openvino\llama-server.exe"
$port  = 8010
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "GPU"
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

$log = "results\ovddim-gpu.log"; $err = "results\ovddim-gpu.err"
Write-Host "##### qwen3.5 GPU + DEBUG_DYNAMIC_DIMS=1 #####"
$a = @("--model", $model, "--host", "127.0.0.1", "--port", "$port",
       "--n-gpu-layers", "32", "--jinja", "--ctx-size", "2048")
$p = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden `
       -RedirectStandardOutput $log -RedirectStandardError $err
$ok = Wait-Ready $p 180
if ($ok) {
  try {
    $body = @{ model="x"; messages=@(@{role="user";content="Say OK"});
               max_tokens=8; temperature=0; chat_template_kwargs=@{enable_thinking=$false} }
    $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
             -Body ($body | ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 120
    Write-Host ("[text] " + $resp.choices[0].message.content)
  } catch { Write-Host ("[gen] " + $_.Exception.Message) }
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Start-Sleep -Seconds 2
Write-Host "=== dump captured ==="
Write-Host ("log size: " + (Get-Item $log).Length + " bytes")
Write-Host ("err size: " + (Get-Item $err).Length + " bytes")
