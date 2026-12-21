@echo off
call "C:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat" x64 || exit /b 1
set T=H:\opencl-prov\lib
set LIBEXE=C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\lib.exe
rem rigenera il def SENZA PRIVATE
powershell -NoProfile -Command "$dump='C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\dumpbin.exe'; $raw=& $dump /exports C:\Windows\System32\OpenCL.dll 2^>^&1; $names=@(); foreach($l in $raw){ $m=[regex]::Match($l,'^\s*\d+\s+[0-9A-Fa-f]+\s+[0-9A-Fa-f]+\s+(cl[A-Za-z0-9_]+)\s*$'); if($m.Success){$names+=$m.Groups[1].Value} }; $sb=New-Object System.Text.StringBuilder; [void]$sb.AppendLine('LIBRARY OpenCL'); [void]$sb.AppendLine('EXPORTS'); foreach($n in $names){[void]$sb.AppendLine('  '+$n)}; Set-Content -Path '$T\OpenCL.def' -Value $sb.ToString() -Encoding ascii; Write-Host ('names: '+$names.Count)"
del /Q %T%\opencl.lib 2>nul
%LIBEXE% /nologo /def:%T%\OpenCL.def /out:%T%\opencl.lib
echo lib exit %errorlevel%
%LIBEXE% /nologo /list %T%\opencl.lib | find /c "OpenCL.dll"
echo "=== test link completo ==="
cd /d H:\cltest
cl.exe /nologo /EHsc /W3 %T%\..\..\cltest\main.cpp /I"H:\opencl-prov\include" /link %T%\opencl.lib /OUT:H:\cltest\testfull.exe
echo full-link %errorlevel%
if exist H:\cltest\testfull.exe (echo FULL LINK SUCCESS) else (echo FULL LINK FAILED)
