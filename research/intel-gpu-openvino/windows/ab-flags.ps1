# Bisect flag: stessa exec, stesse flags variate.
# A) CLI  + --no-kv-unified  (flag del server)  -> se garbage, il flag e' il trigger
# B) CLI  default            (già pulito: controllo)
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'

Write-Host "=== A) CLI OV-CPU + --no-kv-unified ==="
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --no-kv-unified > results\abA-cli-nokvu.txt 2> results\abA-cli-nokvu.err
Write-Host "=== B) CLI OV-CPU + --parallel 1 --no-kv-unified ==="
& "bin-openvino\llama-cli.exe" -m $model -p $prompt -n 24 --temp 0 --top-p 1 --jinja -t 8 `
  --parallel 1 --no-kv-unified > results\abB-cli-p1-nokvu.txt 2> results\abB-cli-p1-nokvu.err

foreach ($f in "abA-cli-nokvu","abB-cli-p1-nokvu") {
  $txt = "results\$f.txt"; $err = "results\$f.err"
  $n_mismatch = 0
  if (Test-Path $err) { $n_mismatch = (Select-String -Path $err -Pattern 'dynamic dim value mismatch' | Measure-Object).Count }
  Write-Host "`n===== $f : mismatch=$n_mismatch ====="
  $gen = (iconv -f UTF-16LE -t UTF-8 $txt 2>/dev/null | Out-String)
  # stampo l'ultima porzione prima di 'Prompt:'
  $idx = $gen.LastIndexOf('Write a short')
  if ($idx -ge 0) { Write-Host $gen.Substring($idx, [Math]::Min(400, $gen.Length-$idx)) }
  else { Write-Host $gen.Substring([Math]::Max(0,$gen.Length-500)) }
}
Write-Host "=== FATTO ==="
