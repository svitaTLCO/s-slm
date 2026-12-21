# One-shot Windows toolchain + OpenVINO SDK setup, everything on H: (C: is full).
# - MSVC 2022 Build Tools -> H:\vs2022bt (minimal VC components)
# - CMake portable -> H:\cmake
# - Ninja portable -> H:\ninja
# - OpenVINO SDK 2026.5.1.23908 -> H:\openvino_toolkit
$ErrorActionPreference = "Stop"
$log = "C:\Progetti\llama-server-iris\results\setup-win.log"
function Step($name, $script) {
  Write-Host ("### {0}" -f $name) | Tee-Object -FilePath $log -Append
  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  try { & $script; Write-Host ("OK {0} ({1}s)" -f $name, $sw.Elapsed.TotalSeconds) | Tee-Object -FilePath $log -Append }
  catch { Write-Host ("FAIL {0}: {1}" -f $name, $_.Exception.Message) | Tee-Object -FilePath $log -Append }
}

# 1) MSVC Build Tools (direct installer, deterministic; install on H:)
Step "vs-buildtools" {
  $exe = "C:\Progetti\llama-server-iris\vs_buildtools.exe"
  if (!(Test-Path "H:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat")) {
    Invoke-WebRequest -Uri "https://aka.ms/vs/17/release/vs_buildtools.exe" -OutFile $exe
    $p = Start-Process -FilePath $exe -ArgumentList @(
      "--add","Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
      "--add","Microsoft.VisualStudio.Component.VC.Latest.CMakeSupport",
      "--installPath","H:\vs2022bt",
      "--norestart","--nocache","--passive","--wait") -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "vs_buildtools exit $($p.ExitCode)" }
  } else { "already installed" }
  Test-Path "H:\vs2022bt\VC\Auxiliary\Build\vcvarsall.bat"
}

# 2) CMake portable
Step "cmake" {
  if (!(Test-Path "H:\cmake\bin\cmake.exe")) {
    $z = "C:\Progetti\llama-server-iris\cmake.zip"
    Invoke-WebRequest -Uri "https://github.com/Kitware/CMake/releases/download/v3.31.6/cmake-3.31.6-windows-x86_64.zip" -OutFile $z
    Expand-Archive -Path $z -DestinationPath "H:\" -Force
    Rename-Item "H:\cmake-3.31.6-windows-x86_64" "cmake"
    Remove-Item $z
  } else { "already installed" }
  & "H:\cmake\bin\cmake.exe" --version | Select-Object -First 1
}

# 3) Ninja portable
Step "ninja" {
  if (!(Test-Path "H:\ninja\ninja.exe")) {
    $z = "C:\Progetti\llama-server-iris\ninja.zip"
    Invoke-WebRequest -Uri "https://github.com/ninja-build/ninja/releases/download/v1.12.1/ninja-win.zip" -OutFile $z
    Expand-Archive -Path $z -DestinationPath "H:\ninja" -Force
    Remove-Item $z
  } else { "already installed" }
  & "H:\ninja\ninja.exe" --version
}

# 4) OpenVINO SDK (full toolkit, for headers + cmake config)
Step "openvino-sdk" {
  if (!(Test-Path "H:\openvino_toolkit")) {
    New-Item -ItemType Directory -Path "H:\openvino_toolkit" -Force | Out-Null
  }
  $found = Get-ChildItem "H:\openvino_toolkit" -Directory |
           Where-Object { Test-Path (Join-Path $_.FullName "runtime\cmake\OpenVINOConfig.cmake") }
  if (-not $found) {
    $z = "C:\Progetti\llama-server-iris\openvino.zip"
    $url = "https://storage.openvinotoolkit.org/repositories/openvino/packages/2026.5.1/windows/openvino_toolkit_windows_2026.5.1.23908.ab249a03430_x86_64.zip"
    Write-Host "downloading $url"
    Invoke-WebRequest -Uri $url -OutFile $z
    Write-Host "extracting (slow)..."
    Expand-Archive -Path $z -DestinationPath "H:\openvino_toolkit" -Force
    Remove-Item $z
  }
  $found = Get-ChildItem "H:\openvino_toolkit" -Directory |
           Where-Object { Test-Path (Join-Path $_.FullName "runtime\cmake\OpenVINOConfig.cmake") }
  if ($found) { Write-Host "SDK OK: $($found.FullName)" } else { throw "OpenVINOConfig.cmake not found under H:\openvino_toolkit" }
}

Write-Host "=== SETUP COMPLETO ===" | Tee-Object -FilePath $log -Append
Get-ChildItem "H:\" -Directory | Select-Object Name, @{n='GB';e={[math]::Round((Get-ChildItem $_.FullName -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum/1GB,1)}} | Format-Table -AutoSize
