# Attendere che la Windows SDK finisca (rc.exe presente), poi rilancia la build.
$ErrorActionPreference = "Continue"
$rc = "C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\rc.exe"
$win = "C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x86\rc.exe"
$start = Get-Date
$deadline = (Get-Date).AddMinutes(25)

Write-Host "=== wait-sdk-build: attendo rc.exe ==="
$found = $false
while ((Get-Date) -lt $deadline) {
  $rcpath = $null
  if (Test-Path $rc) { $rcpath = $rc }
  elseif (Test-Path $win) { $rcpath = $win }
  else {
    # cerca rc.exe in qualsiasi versione SDK bin
    $cand = Get-ChildItem 'C:\Program Files (x86)\Windows Kits\10\bin' -Recurse -Filter 'rc.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cand) { $rcpath = $cand.FullName }
  }
  if ($rcpath) { $found = $true; Write-Host ("SDK PRONTO: " + $rcpath); break }
  # se msiexec e' sparito e ancora niente rc.exe -> installazione probabilmente fallita
  $msi = Get-Process msiexec,winsdkinstaller,setup,vs_buildtools -ErrorAction SilentlyContinue
  if (-not $msi) { Write-Host "NESSUN installer in corso e rc.exe assente -> possibile fallback"; break }
  Start-Sleep 30
}

if (-not $found) {
  $anyRc = Get-ChildItem 'C:\Program Files (x86)\Windows Kits\10\bin' -Recurse -Filter 'rc.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($anyRc) { $found = $true; Write-Host ("rc.exe trovato (fallback): " + $anyRc.FullName) }
}
if (-not $found) { Write-Host "SDK NON DISPONIBILE -> build non avviata"; exit 2 }

# rilancia la build
Write-Host "=== lancio build-ov.bat ==="
& cmd /c 'C:\Progetti\llama-server-iris\build-ov.bat' *>&1 | Out-File 'H:\llama-cpp-ov\build-ov.out'
$code = $LASTEXITCODE
Write-Host ("build exit " + $code + " dopo " + [int]((Get-Date) - $start).TotalSeconds + "s")
if (Test-Path "H:\llama-cpp-ov\build-ov\Release\llama-server.exe") {
  Write-Host ("LLAMA-SERVER BUILT: " + (Get-Item "H:\llama-cpp-ov\build-ov\Release\llama-server.exe").Length + " bytes")
} else {
  Write-Host "llama-server.exe NON TROVATO"
  Get-Content 'H:\llama-cpp-ov\build-ov.out' -Tail 30
}
Write-Host "=== done ==="
