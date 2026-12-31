$ErrorActionPreference = "Continue"
Start-Transcript -Path "C:\EYERING\stt_setup.log" -Force
try {
    $u = "https://raw.githubusercontent.com/jinchul631-dot/jinchul631-dot.github.io/43f8d83bf62815bff1038b600c7b09c390e9d9fb/eyering/eyering_stt.py"
    Write-Host "1) Downloading eyering_stt.py..."
    Invoke-WebRequest -UseBasicParsing $u -OutFile "C:\EYERING\eyering_stt.py"
    Write-Host "2) Installing faster-whisper..."
    $py = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $py) { $py = "py" }
    & $py -m pip install faster-whisper
    Write-Host "3) Running STT on C:\EYERING\latest_audio.wav (base, ko)..."
    $env:PYTHONIOENCODING = "utf-8"
    & $py "C:\EYERING\eyering_stt.py" "C:\EYERING\latest_audio.wav" base ko
    Write-Host "=== STT_SETUP_DONE ==="
} catch {
    Write-Host "STT_SETUP_ERR: $_"
} finally {
    Stop-Transcript
}
