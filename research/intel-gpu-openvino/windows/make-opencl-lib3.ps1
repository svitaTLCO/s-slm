# Regenera il def SENZA PRIVATE, poi crea la lib.
$ErrorActionPreference = "Continue"
$dump = 'C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\dumpbin.exe'
$lib  = 'C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\lib.exe'
$def  = 'H:\opencl-prov\lib\OpenCL.def'
$out  = 'H:\opencl-prov\lib\opencl.lib'
$raw = & $dump /exports C:\Windows\System32\OpenCL.dll 2>&1
$names = @()
foreach ($l in $raw) {
    $m = [regex]::Match($l, '^\s*\d+\s+[0-9A-Fa-f]+\s+[0-9A-Fa-f]+\s+(cl[A-Za-z0-9_]+)\s*$')
    if ($m.Success) { $names += $m.Groups[1].Value }
}
'names: ' + $names.Count
$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine('LIBRARY OpenCL')
[void]$sb.AppendLine('EXPORTS')
foreach ($n in $names) { [void]$sb.AppendLine('  ' + $n) }
Set-Content -Path $def -Value $sb.ToString() -Encoding ascii
'PRIVATO presente nel def? ' + (Select-String -Path $def -Pattern 'PRIVATE' | Measure-Object).Count
Remove-Item $out -ErrorAction SilentlyContinue
& $lib /nologo /def:$def /out:$out
'lib exit: ' + $LASTEXITCODE
if (Test-Path $out) { 'members: ' + (& $lib /nologo /list $out | Measure-Object).Count }
