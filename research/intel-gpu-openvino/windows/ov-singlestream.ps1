# Test B2 senza build: qwen3.5 su OpenVINO-GPU in single-stream.
# -no-kv-unified -> cparams.kv_unified=false -> fused_kv_rows=0 -> kv_rows=nullptr
# -> FLASH_ATTN_EXT senza righe KV -> il fused op resta in GPU (niente fallback CPU).
# Confronto col baseline multi-stream: il warning "Flash Attention over K/V rows
# not supported" deve sparire. Se il testo resta garbage -> il garbage viene
# dal bug delle dim dinamiche del conv window (bug 1), non dal fallback FA (bug 2).
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$exe   = "bin-openvino\llama-server.exe"
$port  = 8011
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "GPU"

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { Write-Host "[wait] exited code=$($p.ExitCode)"; return $false }
    try { Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2 | Out-Null; return $true }
    catch { Start-Sleep -Seconds 2 }
  }
  Write-Host "[wait] timeout"; return $false
}

function Gen($p, $port, $content, $maxTok) {
  $body = @{ model="x"; messages=@(@{role="user";content=$content});
             max_tokens=$maxTok; temperature=0; chat_template_kwargs=@{enable_thinking=$false} }
  $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
           -Body ($body|ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 600
  $t=$resp.timings
  Write-Host ("[gen {0} tok @ {1} t/s] " -f $t.predicted_n, [math]::Round($t.predicted_per_second,2))
  Write-Host ("[text] " + $resp.choices[0].message.content)
  Write-Host "---"
}

$log="results\ovss-gpu.log"; $err="results\ovss-gpu.err"
Write-Host "################## qwen3.5 GPU single-stream (-no-kvu, parallel 1) ##################"
$a = @("--model",$model,"--host","127.0.0.1","--port",$port,
       "--n-gpu-layers","32","--jinja","--ctx-size","2048",
       "--parallel","1","--no-kv-unified")
$p = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden `
       -RedirectStandardOutput $log -RedirectStandardError $err
$ok = Wait-Ready $p 240
if ($ok) {
  try {
    Gen $p $port "Write a short haiku about the sea." 32
    Gen $p $port "Reply with exactly: GREEN-OK-42 and nothing else." 16
  } catch { Write-Host ("[gen] ERRORE: " + $_.Exception.Message) }
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Start-Sleep -Seconds 3
Write-Host "=== warning FA-KV-rows nel log (deve essere 0 righe) ==="
Write-Host ("FA-KV-rows reject: " + (Select-String -Path $err -Pattern 'Flash Attention over K/V rows' | Measure-Object).Count)
Write-Host ("dynamic-dim mismatch: " + (Select-String -Path $err -Pattern 'dynamic dim value mismatch' | Measure-Object).Count)
Write-Host ("resolve_fused_ops: " + (Select-String -Path $err -Pattern 'resolve_fused_ops' | Measure-Object).Count)
Write-Host "=== FATTO ==="
