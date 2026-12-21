# Stato MSVC install (C:) + lancio test CPU single-stream.
$ErrorActionPreference = "Continue"
'=== vsinstall.log ==='
if (Test-Path 'H:\vsinstall.log') { Get-Content 'H:\vsinstall.log' } else { '(assente)' }
'=== vcvarsall in C:\vs2022bt? ==='
Test-Path 'C:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat'
'=== setup.exe in corso? ==='
$setup = Get-CimInstance Win32_Process -Filter "Name='setup.exe'" -ErrorAction SilentlyContinue
if ($setup) { "SIS ($($setup.Count)): " + ($setup | ForEach-Object { $_.ProcessId }) -join ',' } else { 'NO' }
'=== port 8012 occupato? (per il test CPU) ==='
$port = Test-NetConnection -ComputerName 127.0.0.1 -Port 8012 -WarningAction SilentlyContinue -InformationLevel Quiet
"port8012: " + $port
if ($port) { 'CONFLITTO: fermare prima i server su 8012'; exit 2 }
'=== lancio test CPU single-stream (distaccato) ==='
$log = 'H:\cpuss.log'
Remove-Item $log -ErrorAction SilentlyContinue
$p = Start-Process -FilePath 'powershell.exe' -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','C:\Progetti\llama-server-iris\ov-cpu-singlestream.ps1' -WindowStyle Hidden -RedirectStandardOutput $log
"launched PID: " + $p.Id
'=== FATTO ==='
