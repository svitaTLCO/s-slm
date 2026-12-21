@echo off
rem Build H:\llama-cpp-ov con MSVC + OpenVINO SDK 2026.5.1 + OpenCL prov. (single cmd context)
setlocal
echo === [1/5] setup MSVC ===
call "C:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat" x64 || (echo vcvarsall FAILED & exit /b 1)
where cl.exe
echo === [2/5] setup OpenVINO SDK ===
call "H:\openvino_toolkit\openvino_toolkit_windows_2026.5.1.23908.ab249a03430_x86_64\setupvars.bat"
echo OpenVINO_DIR=%OpenVINO_DIR%
echo === [3/5] cmake configure ===
cd /d C:\Progetti\llama-server-iris
H:\cmake\bin\cmake.exe -S H:\llama-cpp-ov -B H:\llama-cpp-ov\build-ov -G Ninja ^
  -DCMAKE_MAKE_PROGRAM=H:\ninja\ninja.exe ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DGGML_OPENVINO=ON ^
  -DLLAMA_BUILD_TESTS=OFF ^
  -DLLAMA_BUILD_EXAMPLES=OFF ^
  -DLLAMA_BUILD_TOOLS=ON ^
  -DOPENCL_ROOT="H:\opencl-prov" ^
  -DOPENCL_INCLUDE_DIR="H:\opencl-prov\include" ^
  -DOPENCL_LIBRARY="H:\opencl-prov\lib\opencl.lib"
if errorlevel 1 (echo CONFIGURE FAILED & exit /b 1)
echo configure OK
echo === [4/5] cmake build ===
H:\cmake\bin\cmake.exe --build H:\llama-cpp-ov\build-ov --config Release
echo build exit %errorlevel%
echo === [5/5] artifact ===
if exist "H:\llama-cpp-ov\build-ov\bin\llama-server.exe" (echo LLAMA-SERVER BUILT) else (echo LLAMA-SERVER MISSING)
