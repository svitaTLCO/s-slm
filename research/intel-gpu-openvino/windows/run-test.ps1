# A/B test su normalize_ascii_slug: direct/guided x thinking off/on
# Serve che start-server.bat sia gia' in esecuzione su 127.0.0.1:8005.
# Risultati in .\results\  (WSL li legge da /mnt/c/progetti/llama-server-iris/results)
$ErrorActionPreference = "Stop"
$server = "http://127.0.0.1:8005"
$root   = $PSScriptRoot
if ([string]::IsNullOrEmpty($root)) { $root = Split-Path -Parent $MyInvocation.MyCommand.Path }
$outDir = Join-Path $root "results"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# --- verifica server + modello ---
try {
    $models = Invoke-RestMethod -Uri "$server/v1/models" -Method Get -TimeoutSec 5
} catch {
    Write-Host "[ERRORE] Server non raggiungibile su $server - lanciali prima start-server.bat"
    exit 1
}
$models | ConvertTo-Json -Depth 5 | Set-Content -Path (Join-Path $outDir "models.json") -Encoding UTF8
$modelId = $models.data[0].id
Write-Host "[info] modello servito: $modelId"

$directPrompt = "Implement only a Python function normalize_ascii_slug(text) that lowercases ASCII letters, replaces each run of non-ASCII-alphanumeric characters with one hyphen, and strips leading or trailing hyphens. Return only complete Python source code. Do not add imports, tests, prose, classes, or any other functions."
$guidedPrompt = $directPrompt + "`r`n`r`nJev-selected implementation shape: minimal_pure_function."

# warmup (non conteggiato)
$warm = @{ model = $modelId; messages = @(@{ role = "user"; content = "Reply with READY." })
           max_tokens = 10; temperature = 0; chat_template_kwargs = @{ enable_thinking = $false } }
Invoke-RestMethod -Uri "$server/v1/chat/completions" -Method Post -Body ($warm | ConvertTo-Json -Depth 6) `
    -ContentType "application/json" -TimeoutSec 120 | Out-Null
Write-Host "[info] warmup fatto"

$cases = @(
    @{ name = "direct-notalk"; prompt = $directPrompt; talk = $false },
    @{ name = "direct-talk";   prompt = $directPrompt; talk = $true  },
    @{ name = "guided-notalk"; prompt = $guidedPrompt; talk = $false },
    @{ name = "guided-talk";   prompt = $guidedPrompt; talk = $true  }
)

foreach ($c in $cases) {
    $body = @{ model = $modelId; messages = @(@{ role = "user"; content = $c.prompt })
               temperature = 0.2; seed = 1 }
    if (-not $c.talk) { $body["chat_template_kwargs"] = @{ enable_thinking = $false } }
    $json = $body | ConvertTo-Json -Depth 6

    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $resp = Invoke-RestMethod -Uri "$server/v1/chat/completions" -Method Post -Body $json `
        -ContentType "application/json" -TimeoutSec 600
    $sw.Stop()

    $msg = $resp.choices[0].message
    $content = [string]$msg.content
    $reasoning = [string]$msg.reasoning
    if ([string]::IsNullOrEmpty($reasoning)) { $reasoning = [string]$msg.reasoning_content }

    # salva risposta integrale
    $resp | ConvertTo-Json -Depth 10 | Set-Content -Path (Join-Path $outDir "$($c.name).json") -Encoding UTF8

    # estrae solo il codice (fence opzionale)
    $code = $content
    $m = [regex]::Match($content, "(?s)\A```(?:python|py)?\s*\n(.*?)\n?```\s*\z")
    if ($m.Success) { $code = $m.Groups[1].Value }
    Set-Content -Path (Join-Path $outDir "$($c.name).py") -Value $code -Encoding UTF8

    $tok = $resp.usage.completion_tokens
    $tps = if ($sw.Elapsed.TotalSeconds -gt 0) { [math]::Round($tok / $sw.Elapsed.TotalSeconds, 2) } else { 0 }
    Write-Host ("[{0}] {1}s  out_tokens={2} ({3} tok/s)  reasoning_len={4}" -f `
        $c.name, [math]::Round($sw.Elapsed.TotalSeconds, 1), $tok, $tps, $reasoning.Length)
}

# meta per verifica da WSL
$meta = @{ timestamp = (Get-Date).ToString("o"); model = $modelId;
           server = $server; direct_prompt = $directPrompt;
           guided_prompt = $guidedPrompt;
           cases = $cases | ForEach-Object { $_.name } }
$meta | ConvertTo-Json -Depth 5 | Set-Content -Path (Join-Path $outDir "meta.json") -Encoding UTF8
Write-Host "[fatto] risultati in: $outDir"
