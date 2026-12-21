# Provisioning OpenCL minimale per find_package(OpenCL REQUIRED):
# header Khronos + import .lib generato dagli export di C:\Windows\System32\OpenCL.dll
$ErrorActionPreference = "Stop"
$dest = "H:\opencl-prov"
New-Item -ItemType Directory -Path "$dest\include\CL" -Force | Out-Null
New-Item -ItemType Directory -Path "$dest\lib" -Force | Out-Null

Write-Host "=== scarico header Khronos OpenCL ==="
$base = "https://raw.githubusercontent.com/KhronosGroup/OpenCL-Headers/main/CL"
Invoke-WebRequest "$base\opencl.h" -OutFile "$dest\include\CL\opencl.h"
try { Invoke-WebRequest "$base\cl.h" -OutFile "$dest\include\CL\cl.h" } catch {
  Set-Content "$dest\include\CL\cl.h" "#include ""opencl.h"""
}
Get-ChildItem "$dest\include\CL" | Select-Object Name,Length

Write-Host "=== dumpbin exports di OpenCL.dll ==="
$dumpbin = Get-ChildItem "C:\vs2022bt\VC\Tools\MSVC\*\bin\Hostx64\x64\dumpbin.exe" | Select-Object -First 1
$lib = Get-ChildItem "C:\vs2022bt\VC\Tools\MSVC\*\bin\Hostx64\x64\lib.exe" | Select-Object -First 1
& $dumpbin.FullName /exports "C:\Windows\System32\OpenCL.dll" > "$dest\exports.txt"
$exports = @()
foreach ($l in (Get-Content "$dest\exports.txt")) {
  if ($l -match '^\s*\d+\s+\d+\s+\S+\s+(\w+)\s*$') { $exports += $Matches[1] }
}
Write-Host ("export trovati: {0}" -f $exports.Count)

$def = "LIBRARY OpenCL`r`nEXPORTS`r`n" + (($exports -join "`r`n"))
Set-Content "$dest\opencl.def" $def

Write-Host "=== genero opencl.lib ==="
& $lib.FullName /def:"$dest\opencl.def" /machine:x64 /out:"$dest\lib\opencl.lib" 2>&1 | Select-Object -First 5
if (Test-Path "$dest\lib\opencl.lib") {
  Get-Item "$dest\lib\opencl.lib" | Select-Object Name,Length
  Write-Host "OPENCL PROVISIONING OK"
} else {
  Write-Host "OPENCL PROVISIONING FALLITO"
  exit 1
}
