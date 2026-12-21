@echo off
rem Definitive test: link a small program using clFinish against the generated import lib.
call "C:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat" x64 || exit /b 1
cd /d H:\cltest
set T=H:\cltest
echo #include ^<CL/cl.h^> > %T%\main.cpp
echo #include ^<cstdio^> >> %T%\main.cpp
echo int main() { >> %T%\main.cpp
echo   cl_uint n = 0; >> %T%\main.cpp
echo   clGetPlatformIDs(0, nullptr, ^&n); >> %T%\main.cpp
echo   clFinish(nullptr); >> %T%\main.cpp
echo   clReleaseContext(nullptr); >> %T%\main.cpp
echo   clReleaseCommandQueue(nullptr); >> %T%\main.cpp
echo   clReleaseDevice(nullptr); >> %T%\main.cpp
echo   std::printf("ok %%u\n", n); >> %T%\main.cpp
echo   return 0; >> %T%\main.cpp
echo } >> %T%\main.cpp
cl.exe /nologo /EHsc /W3 %T%\main.cpp /I"H:\opencl-prov\include" /link H:\opencl-prov\lib\opencl.lib /OUT:%T%\testapp.exe
echo CL EXIT %errorlevel%
if exist %T%\testapp.exe (echo LINK SUCCESS) else (echo LINK FAILED)
