# A/B: native ggml CPU vs OpenVINO CPU. Ogni run redirect su file, testo generato estratto da '>> '.
$ErrorActionPreference = "Continue"
Set-Location "C:\Progetti\llama-server-iris"
Set-Item -Path Env:GGML_OPENVINO_DEVICE -Value "CPU"
$model = "models\qwen3.5-4b-q4_k_m.gguf"
$prompt = 'Write a short haiku about the sea.'

$cmd = @("-m",$model,"-p",$prompt,"-n","32","--temp","0","--top-p","1","--jinja","-t","8")
Write-Host "=== NATIVE ggml CPU ==="
& "bin-cpu\llama-cli.exe" $cmd > results\ab-native.txt 2> results\ab-native.err
Write-Host "=== OpenVINO CPU ==="
& "bin-openvino\llama-cli.exe" $cmd > results\ab-ov.txt 2> results\ab-ov.err
Write-Host "=== done ==="
Get-ChildItem results\ab-native.txt,results\ab-ov.txt | Select-Object Name,Length
