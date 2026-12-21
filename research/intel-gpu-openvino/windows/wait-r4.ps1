# Attendere che R4 (llama-cli ngl=1) finisca, poi stampa testo + errori chiave.
$ErrorActionPreference = "Continue"
Write-Host "=== wait R4 ==="
$last = $null
while ($true) {
  $ps = Get-Process llama-cli -ErrorAction SilentlyContinue
  if (-not $ps) { break }
  if ($ps[0].Id -ne $last) { $last = $ps[0].Id; Write-Host ("llama-cli pid " + $last) }
  Start-Sleep 15
}
Write-Host "=== R4 terminato ==="
$txt = "C:\Progetti\llama-server-iris\results\bs4_r4.txt"
if (Test-Path $txt) {
  $raw = Get-Content $txt -Raw -Encoding Unicode
  $m = [regex]::Match($raw, "(?s)Write a short haiku about the sea\.\s*\n(.*?)(?:\n Prompt:|\nExiting|\Z)")
  Write-Host ("TEXT: " + ($m.Groups[1].Value -replace "`r","").Trim())
} else { Write-Host "txt mancante" }
$err = "C:\Progetti\llama-server-iris\results\bs4_r4.err"
if (Test-Path $err) {
  $rej = (Select-String -Path $err -Pattern 'not supported|unsupported|CONVERSION|GATED_DELTA|compute error|error -1' -ErrorAction SilentlyContinue | Measure-Object).Count
  $mm  = (Select-String -Path $err -Pattern 'dynamic dim value mismatch' -ErrorAction SilentlyContinue | Measure-Object).Count
  Write-Host ("reject/err-lines=" + $rej + " mismatch-warn=" + $mm)
}
Write-Host "=== done ==="
