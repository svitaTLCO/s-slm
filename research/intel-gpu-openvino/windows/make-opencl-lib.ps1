# Regenera opencl.lib completo da OpenCL.dll (sistema), con lib /def.
$ErrorActionPreference = "Stop"
$dump = 'C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\dumpbin.exe'
$lib  = 'C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\lib.exe'
$dll  = 'C:\Windows\System32\OpenCL.dll'
$def  = 'H:\opencl-prov\lib\OpenCL.def'
$out  = 'H:\opencl-prov\lib\opencl.lib'

$raw = & $dump /exports $dll 2>&1
$exports = @()
foreach ($line in $raw) {
    # formato: "     1   123   0ABCDEF   clGetPlatformIDs"  (ordinal, rva, addr, name)
    $m = [regex]::Match($line, '^\s*\d+\s+[0-9A-Fa-f]+\s+[0-9A-Fa-f]+\s+(cl[A-Za-z0-9_]+)\s*$')
    if ($m.Success) { $exports += $m.Groups[1].Value }
}
'export count: ' + $exports.Count
if ($exports.Count -eq 0) { 'ERRORE: nessun export trovato' ; exit 1 }

$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine('LIBRARY OpenCL')
[void]$sb.AppendLine('EXPORTS')
foreach ($e in $exports) { [void]$sb.AppendLine(('  ' + $e + '  PRIVATE')) }
Set-Content -Path $def -Value $sb.ToString() -Encoding ascii
'def: ' + (Get-Item $def).Length + ' bytes'

Remove-Item $out -ErrorAction SilentlyContinue
& $lib /nologo /def:$def /out:$out
'lib exit: ' + $LASTEXITCODE
if (Test-Path $out) { 'opencl.lib: ' + (Get-Item $out).Length + ' bytes' } else { 'opencl.lib MANCANTE' }
