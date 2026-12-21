# Benchmark definitivo 4B: 3 path funzionanti + conferma stall OpenVINO-CPU.
# Stesso GGUF, stesso prompt chat, thinking off, 3 run da 64 token per punto.
# Output: results\final-bench.json
$ErrorActionPreference = "Stop"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$out = "results\final-bench.json"
$port = 8005

function Start-Server($exe, $ngl) {
  $a = @("--model", $model, "--host", "127.0.0.1", "--port", "$port",
         "--gpu-layers", "$ngl", "--jinja", "--ctx-size", "4096")
  Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden
}

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { throw "server uscito con code $($p.ExitCode)" }
    try { return (Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2).data[0].id }
    catch { Start-Sleep -Seconds 2 }
  }
  throw "timeout attesa server pronto"
}

function Stop-Server($p) {
  if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
  Start-Sleep -Seconds 3
}

function Chat($modelId, $maxTok, $timeoutSec) {
  $body = @{
    model = $modelId
    messages = @(@{ role = "user"; content = "Write a short haiku about the sea." })
    max_tokens = $maxTok
    temperature = 0
    chat_template_kwargs = @{ enable_thinking = $false }
  }
  Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/chat/completions" -Method Post `
    -Body ($body | ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec $timeoutSec
}

function Run-Case($label, $exe, $ngl, $device, $warmTimeout) {
  Write-Host ("===== {0} =====" -f $label)
  if ($device) { $env:GGML_OPENVINO_DEVICE = $device }
  else { Remove-Item Env:GGML_OPENVINO_DEVICE -ErrorAction SilentlyContinue }
  $p = Start-Server $exe $ngl
  try {
    $modelId = Wait-Ready $p 240
    # warmup (JIT kernel), non conteggiato
    Chat $modelId 16 $warmTimeout | Out-Null
    $runs = @()
    for ($i = 1; $i -le 3; $i++) {
      $resp = Chat $modelId 64 600
      $t = $resp.timings
      $runs += [pscustomobject]@{
        rep     = $i
        tokens  = $t.predicted_n
        gen_tps = [math]::Round($t.predicted_per_second, 2)
        gen_ms  = [math]::Round($t.predicted_ms, 0)
        pp_tps  = [math]::Round($t.prompt_per_second, 2)
        text    = $resp.choices[0].message.content
      }
      Write-Host ("  rep${i}: {0} tok a {1} t/s ({2:N0} ms)" -f $runs[-1].tokens, $runs[-1].gen_tps, $runs[-1].gen_ms)
    }
    [pscustomobject]@{ label = $label; exe = $exe; ngl = $ngl; device = $device; ok = $true; runs = $runs }
  } catch {
    Write-Host ("  ERRORE: {0}" -f $_.Exception.Message)
    [pscustomobject]@{ label = $label; exe = $exe; ngl = $ngl; device = $device; ok = $false; error = $_.Exception.Message }
  } finally {
    Stop-Server $p
  }
}

$pts = @(
  @{ label = "CPU-nativo";      exe = "bin-cpu\llama-server.exe";      ngl = 0;  device = $null },
  @{ label = "Vulkan-CPU";      exe = "bin\llama-server.exe";          ngl = 0;  device = $null },
  @{ label = "Vulkan-mix-16";   exe = "bin\llama-server.exe";          ngl = 16; device = $null },
  @{ label = "Vulkan-GPU-32";   exe = "bin\llama-server.exe";          ngl = 32; device = $null },
  @{ label = "OpenVINO-GPU-32"; exe = "bin-openvino\llama-server.exe"; ngl = 32; device = "GPU" },
  @{ label = "OpenVINO-CPU-0";  exe = "bin-openvino\llama-server.exe"; ngl = 0;  device = "CPU" }
)

$result = @()
foreach ($pt in $pts) {
  $warmT = if ($pt.label -eq "OpenVINO-CPU-0") { 90 } else { 300 }
  $result += Run-Case $pt.label $pt.exe $pt.ngl $pt.device $warmT
}
$result | ConvertTo-Json -Depth 6 | Set-Content -Path $out -Encoding UTF8
Write-Host ("FATTO -> {0}" -f $out)
