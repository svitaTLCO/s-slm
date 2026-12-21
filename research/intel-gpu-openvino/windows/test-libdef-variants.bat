@echo off
call "C:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat" x64 || exit /b 1
set T=H:\cltest
cd /d %T%
set LIBEXE=C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\lib.exe
set DUMP=C:\vs2022bt\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\dumpbin.exe

echo ===== A: LIBRARY + no PRIVATE =====
( echo LIBRARY OpenCL
  echo EXPORTS
  echo   clFinish
  echo   clReleaseContext ) > %T%\a.def
%LIBEXE% /nologo /def:%T%\a.def /out:%T%\a.lib
echo exit %errorlevel%
echo members:
%LIBEXE% /nologo /list %T%\a.lib
echo clFinish thunk?
%DUMP% /symbols %T%\a.lib 2^>^&1 | findstr /I "clFinish"

echo ===== B: no LIBRARY line =====
( echo EXPORTS
  echo   clFinish
  echo   clReleaseContext ) > %T%\b.def
%LIBEXE% /nologo /def:%T%\b.def /out:%T%\b.lib
echo exit %errorlevel%
echo members:
%LIBEXE% /nologo /list %T%\b.lib
echo clFinish thunk?
%DUMP% /symbols %T%\b.lib 2^>^&1 | findstr /I "clFinish"

echo ===== link test with B =====
cl.exe /nologo /EHsc /W3 %T%\main.cpp /I"H:\opencl-prov\include" /link %T%\b.lib /OUT:%T%\testb.exe
echo linkB %errorlevel%
if exist %T%\testb.exe (echo B WORKS) else (echo B FAILS)

echo ===== link test with A =====
cl.exe /nologo /EHsc /W3 %T%\main.cpp /I"H:\opencl-prov\include" /link %T%\a.lib /OUT:%T%\testa.exe
echo linkA %errorlevel%
if exist %T%\testa.exe (echo A WORKS) else (echo A FAILS)
