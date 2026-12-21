$ErrorActionPreference = "Stop"
Set-Location "C:\Progetti\llama-server-iris"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$out = "results\server-bench.json"
$port = 8005
$env:GGML_OPENVINO_DEVICE = "GPU"

function Start-Server($ngl) {
  $args = @("--model", $model, "--host", "127.0.0.1", "--port", "$port",
            "--gpu-layers", "$ngl", "--jinja", "--ctx-size", "4096")
  $p = Start-Process -FilePath "bin-openvino\llama-server.exe" -ArgumentList $args `
         -PassThru -WindowStyle Hidden
  return $p
}

function Wait-Ready($p, $timeoutSec) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
    if ($p.HasExited) { throw "server uscito con code $($p.ExitCode)" }
    try {
      $r = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/models" -TimeoutSec 2
      return $r.data[0].id
    } catch { Start-Sleep -Seconds 2 }
  }
  throw "timeout attesa server pronto"
}

function Stop-Server($p) {
  if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
  Start-Sleep -Seconds 3
}

function Run-Case($ngl, $label) {
  Write-Host ("===== {0} (ngl={1}) =====" -f $label, $ngl)
  $p = Start-Server $ngl
  try {
    $modelId = Wait-Ready $p 180
    # 1 run di warmup (JIT kernel, non conteggiato)
    $warm = @{ model = $modelId; prompt = "Say ready."; max_tokens = 8; temperature = 0
               chat_template_kwargs = @{ enable_thinking = $false } }
    Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/completions" -Method Post `
      -Body ($warm | ConvertTo-Json -Depth 5) -ContentType "application/json" -TimeoutSec 300 | Out-Null
    # run vero: 64 token, 3 ripetizioni
    $runs = @()
    for ($i = 1; $i -le 3; $i++) {
      $body = @{ model = $modelId; prompt = "Write a short haiku about the sea.";
                 max_tokens = 64; temperature = 0
                 chat_template_kwargs = @{ enable_thinking = $false } }
      $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$port/v1/completions" -Method Post `
        -Body ($body | ConvertTo-Json) -ContentType "application/json" -TimeoutSec 600
      $t = $resp.timings
      $runs += [pscustomobject]@{
        rep = $i
        tokens = $t.predicted_n
        gen_tps = [math]::Round($t.predicted_per_second, 2)
        gen_ms  = [math]::Round($t.predicted_ms, 0)
        pp_tps  = [math]::Round($t.prompt_per_second, 2)
        text    = $resp.choices[0].text
      }
      Write-Host ("  rep{i}: {0} tok a {1} t/s ({2:N0} ms)" -f $i, $runs[-1].tokens, $runs[-1].gen_tps, $runs[-1].gen_ms)
    }
    $runs | ConvertTo-Json -Depth 4
    [pscustomobject]@{ label = $label; ngl = $ngl; runs = $runs }
  } finally {
    Stop-Server $p
  }
}

$result = @(
  (Run-Case 0  "CPU-puro"),
  (Run-Case 16 "Bilanciato-16"),
  (Run-Case 32 "GPU-completo")
)
$result | ConvertTo-Json -Depth 6 | Set-Content -Path $out -Encoding UTF8
Write-Host ("FATTO -> {0}" -f $out)
