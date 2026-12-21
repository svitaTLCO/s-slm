Write-Host "=== Intel OpenCL SDK / headers in Program Files ==="
Get-ChildItem 'C:\Program Files (x86)\Intel','C:\Program Files\Intel' -Recurse -Filter 'opencl.h' -ErrorAction SilentlyContinue | Select-Object -First 10 FullName
Write-Host "=== vcpkg gia presente ==="
Test-Path 'C:\vcpkg\vcpkg.exe'
Write-Host "=== H: vcpkg / opencl provisioning ==="
Test-Path 'H:\vcpkg'
Test-Path 'H:\opencl-prov'
Write-Host "=== spazio C: ==="
[math]::Round((Get-CimInstance Win32_LogicalDisk -Filter 'DeviceID="C:"').FreeSpace/1GB,1)
