# Build fork H:\llama-cpp-ov con MSVC + OpenVINO SDK 2026.5.1 + OpenCL prov.
# Output: H:\llama-cpp-ov\build-ov (Release, Ninja). Target: llama-server + llama-cli.
$ErrorActionPreference = "Stop"
$root = "H:\llama-cpp-ov"
$bdir = "H:\llama-cpp-ov\build-ov"
$log  = "H:\llama-cpp-ov\build-ov.log"

# 1) toolchain MSVC (vcvarsall)
Write-Host "=== [1/4] setup MSVC (vcvarsall x64) ==="
& "C:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat" x64 > $null 2>&1
if ($LASTEXITCODE -ne 0) { Write-Host "vcvarsall FAILED ($LASTEXITCODE)"; exit 1 }
$cl = Get-Command cl.exe -ErrorAction SilentlyContinue
Write-Host ("cl: " + $cl.Source)

# 2) OpenVINO SDK setupvars (setta OpenVINO_DIR + OPENVINO_LIB_PATHS)
Write-Host "=== [2/4] setup OpenVINO SDK ==="
& "H:\openvino_toolkit\openvino_toolkit_windows_2026.5.1.23908.ab249a03430_x86_64\setupvars.bat" > $null 2>&1
Write-Host ("OpenVINO_DIR=" + $env:OpenVINO_DIR)

# 3) configure (Ninja)
Write-Host "=== [3/4] cmake configure ==="
$cmake = "H:\cmake\bin\cmake.exe"
& $cmake -S $root -B $bdir -G Ninja `
  -DCMAKE_BUILD_TYPE=Release `
  -DCMAKE_C_COMPILER="cl.exe" -DCMAKE_CXX_COMPILER="cl.exe" `
  -DGGML_OPENVINO=ON `
  -DLLAMA_BUILD_TESTS=OFF `
  -DLLAMA_BUILD_EXAMPLES=OFF `
  -DLLAMA_BUILD_TOOLS=ON `
  -DOPENCL_ROOT="H:\opencl-prov" `
  -DOPENCL_INCLUDE_DIR="H:\opencl-prov\include" `
  -DOPENCL_LIBRARY="H:\opencl-prov\lib\opencl.lib" `
  *> $log
if ($LASTEXITCODE -ne 0) { Write-Host "CONFIGURE FAILED ($LASTEXITCODE)"; Get-Content $log -Tail 40; exit 1 }
Write-Host "configure OK"

# 4) build
Write-Host "=== [4/4] cmake build ==="
& $cmake --build $bdir --config Release *> $log
Write-Host ("build exit " + $LASTEXITCODE)
if (Test-Path "$bdir\Release\llama-server.exe") { Write-Host "LLAMA-SERVER BUILT: " + (Get-Item "$bdir\Release\llama-server.exe").Length }
else { Write-Host "llama-server.exe NON TROVATO"; Get-Content $log -Tail 40 }
