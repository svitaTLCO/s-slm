# Test lib /def in isolamento: 3 funzioni note.
$ErrorActionPreference = "Continue"
$lib = 'C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\lib.exe'
$tmp = 'H:\cltest'
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$def = "$tmp\test.def"
$out = "$tmp\test.lib"
@'
LIBRARY test
EXPORTS
  clFinish  PRIVATE
  clReleaseContext  PRIVATE
  clGetContextInfo  PRIVATE
'@ | Set-Content $def -Encoding ascii
Write-Host "def:"; Get-Content $def
Write-Host "=== run lib /def ==="
& $lib /nologo /verbose /def:$def /out:$out
Write-Host "exit: $LASTEXITCODE"
Write-Host "=== members ==="
& $lib /nologo /list $out
Write-Host "=== symbols (import thunks) ==="
$dump = 'C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\dumpbin.exe'
& $dump /symbols $out 2>&1 | Select-String -Pattern 'clFinish|clReleaseContext|clGetContextInfo' | ForEach-Object { $_.Line.Trim() }
