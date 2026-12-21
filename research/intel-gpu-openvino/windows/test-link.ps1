# Definitive test: link a small program using clFinish against the generated import lib.
$ErrorActionPreference = "Continue"
$vc = 'C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64'
$tmp = 'H:\cltest'
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$src = "$tmp\main.cpp"
'
#include <CL/cl.h>
#include <cstdio>
int main() {
    cl_uint n = 0;
    clGetPlatformIDs(0, nullptr, &n);
    clFinish(nullptr);
    clReleaseContext(nullptr);
    clReleaseCommandQueue(nullptr);
    clReleaseDevice(nullptr);
    std::printf("ok %u\n", n);
    return 0;
}
' | Set-Content $src -Encoding ascii
Push-Location $vc
& cl.exe /nologo /EHsc /W3 main.cpp /I'H:\opencl-prov\include' /link H:\opencl-prov\lib\opencl.lib /OUT:$tmp\testapp.exe
Write-Host "CL EXIT: $LASTEXITCODE"
Pop-Location
if (Test-Path "$tmp\testapp.exe") { Write-Host "LINK SUCCESS" } else { Write-Host "LINK FAILED" }
