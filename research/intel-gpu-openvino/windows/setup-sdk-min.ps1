# Elevato: installa solo la feature Desktop C++ x64 della Windows 11 SDK (rc.exe + headers + libs).
# Il payload e' gia' scaricato in ProgramData dal VS installer -> veloce.
$ErrorActionPreference = "Continue"
$log = "H:\vsinstall-sdk.log"
"START " + (Get-Date) | Out-File $log
$winsdk = Get-ChildItem "C:\ProgramData\Microsoft\VisualStudio\Packages" -Filter "Win11SDK*" -Directory -ErrorAction SilentlyContinue |
  ForEach-Object { Join-Path $_.FullName "winsdksetup.exe" } |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $winsdk) { "winsdksetup.exe NON TROVATO" | Out-File $log -Append; exit 1 }
# Un singolo stringa gia' quotata: Start-Process spezza gli elementi con spazi.
$args = '/features OptionId.DesktopCPPx64 /quiet /norestart /InstallPath "C:\Program Files (x86)\Windows Kits\10" /Log "%TEMP%\windowssdk\min.log"'
$p = Start-Process -FilePath $winsdk -ArgumentList $args -Wait -PassThru
"INSTALLER EXIT " + $p.ExitCode + " at " + (Get-Date) | Out-File $log -Append
$rc = Get-ChildItem "C:\Program Files (x86)\Windows Kits\10\bin" -Recurse -Filter "rc.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($rc) { "rc.exe: " + $rc.FullName | Out-File $log -Append } else { "rc.exe ASSENTE" | Out-File $log -Append }
"DONE " + (Get-Date) | Out-File $log -Append
