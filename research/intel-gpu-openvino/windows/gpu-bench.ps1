# llama-bench on the OpenVINO build with optional extra environment variables,
# while sampling CPU frequency and GPU engine utilisation.
# Example: .\gpu-bench.ps1 -Tag kq-asym64 -Env "GGML_OPENVINO_REQUANT_KQUANT=q4_asym64_all"
param(
  [string]$Device = "GPU", [string]$Tag = "default", [string[]]$Env = @(),
  [string]$Bin = "bin-openvino", [string]$Model = "models\qwen3.5-4b-q4_k_m.gguf",
  [int]$P = 64, [int]$N = 64, [int]$R = 2, [string[]]$Extra = @()
)
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Get-ChildItem Env:GGML_OPENVINO_* | ForEach-Object { Remove-Item ("Env:" + $_.Name) }
$env:GGML_OPENVINO_DEVICE = $Device
if (Test-Path "H:\ovcm") { $env:GGML_OPENVINO_COMPILED_MODEL_CACHE_DIR = "H:\ovcm" }
foreach ($kv in $Env) { $k, $v = $kv -split "=", 2; Set-Item -Path ("Env:" + $k) -Value $v }
$name = "bench_{0}_{1}" -f $Device.ToLower(), $Tag
$argv = @("-m", $Model, "-p", $P, "-n", $N, "-r", $R, "-o", "json") + $Extra
$t0 = Get-Date
$proc = Start-Process -FilePath "$Bin\llama-bench.exe" -ArgumentList $argv -NoNewWindow -PassThru `
  -RedirectStandardOutput "results\$name.json" -RedirectStandardError "results\$name.err"
$cpuPerf = @(); $gpu = @()
while (-not $proc.HasExited) {
  try {
    $c = Get-Counter -Counter '\Processor Information(_Total)\% Processor Performance', '\GPU Engine(*)\Utilization Percentage' -ErrorAction SilentlyContinue
    $cpuPerf += ($c.CounterSamples | Where-Object { $_.Path -like '*processor performance*' }).CookedValue
    $g = $c.CounterSamples | Where-Object { $_.Path -like '*gpu engine*' -and $_.InstanceName -like ("pid_{0}_*" -f $proc.Id) }
    $gpu += ($g | Measure-Object CookedValue -Sum).Sum
  } catch {}
  Start-Sleep -Milliseconds 1500
}
$secs = [math]::Round(((Get-Date) - $t0).TotalSeconds)
$avg = { param($a) if ($a.Count) { [math]::Round(($a | Measure-Object -Average).Average, 1) } else { "n/a" } }
"[{0}] exit {1} after {2}s | cpu perf% avg {3} | gpu util% avg {4} max {5}" -f $name, $proc.ExitCode, $secs, (& $avg $cpuPerf), (& $avg $gpu), ($gpu | Measure-Object -Maximum).Maximum
try {
  (Get-Content "results\$name.json" -Raw | ConvertFrom-Json) | ForEach-Object {
    "  n_prompt={0} n_gen={1} avg_ts={2:N2} stddev={3:N2}" -f $_.n_prompt, $_.n_gen, $_.avg_ts, $_.stddev_ts }
} catch { "  no json: " + (Get-Content "results\$name.err" -Tail 3) }
