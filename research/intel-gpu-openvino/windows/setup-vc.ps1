# Elevato: installa MSVC Build Tools (solo VC.Tools.x86.x64) su C:\vs2022bt.
# Lanciato con Start-Process -Verb RunAs (serve token elevato per l'installer VS).
$ErrorActionPreference = "Continue"
$log = "H:\vsinstall.log"
"START " + (Get-Date) | Out-File $log
try {
  # H: e' un drive di RETE (DriveType 4): l'installer VS rifiuta i path non locali.
  # C: ha 20 GB liberi -> la toolchain sta su C:\vs2022bt; clone e build restano su H:.
  # Componente CMakeSupport rimosso: non esiste in Build Tools (e' di VS completo)
  # e CMake portatile e' gia' in H:\cmake.
  # VC.Tools.x86.x64 da solo NON porta la Windows SDK (manca rc.exe/mt.exe -> CMake
  # "RC Pass 1: command rc ... failed"). Aggiunto Windows11SDK.26100 (~4 GB).
  $p = Start-Process -FilePath "C:\Progetti\llama-server-iris\vs_buildtools.exe" -ArgumentList @(
    "--add","Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
    "--add","Microsoft.VisualStudio.Component.Windows11SDK.26100",
    "--installPath","C:\vs2022bt",
    "--norestart","--nocache","--passive","--wait") -Wait -PassThru
    # NB: --log NON è valido per l'operazione install (exit 87: "opzione sconosciuta").
    # I log reali escono da soli in %TEMP%\dd_*.log
  "INSTALLER EXIT " + $p.ExitCode + " at " + (Get-Date) | Out-File $log -Append
} catch {
  "INSTALLER THREW: " + $_.Exception.Message + " at " + (Get-Date) | Out-File $log -Append
}
$ok = Test-Path "C:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat"
"VCVARSALL " + $ok + " at " + (Get-Date) | Out-File $log -Append
if ($ok) {
  # versione cl
  $cl = Get-ChildItem "C:\vs2022bt\VC\Tools\MSVC\*\bin\Hostx64\x64\cl.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($cl) { & $cl.FullName /? 2>&1 | Select-Object -First 3 | Out-File $log -Append }
}
"DONE " + (Get-Date) | Out-File $log -Append
