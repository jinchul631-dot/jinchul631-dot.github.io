$ErrorActionPreference = "Stop"
Start-Transcript -Path "C:\EYERING\deploy15.log" -Force
try {
    $u = "https://raw.githubusercontent.com/jinchul631-dot/jinchul631-dot.github.io/main/eyering"
    Write-Host "Downloading 1.5-audio files..."
    Invoke-WebRequest -UseBasicParsing "$u/eyering_server_15.py" -OutFile "C:\EYERING\eyering_server_new.py"
    Invoke-WebRequest -UseBasicParsing "$u/audio_on.bat" -OutFile "C:\EYERING\audio_on.bat"
    Invoke-WebRequest -UseBasicParsing "$u/audio_off.bat" -OutFile "C:\EYERING\audio_off.bat"

    $sz = (Get-Item "C:\EYERING\eyering_server_new.py").Length
    Write-Host "Downloaded size: $sz"
    if ($sz -ne 154678) {
        throw "Unexpected size: $sz"
    }
    $hash = (Get-FileHash "C:\EYERING\eyering_server_new.py" -Algorithm SHA256).Hash.ToLower()
    Write-Host "SHA256: $hash"
    if ($hash -ne "2d7ffca7f2d4c34b56d49a58383196872d821c47eacc1aba198eb683d1de40d9") {
        throw "Unexpected SHA256: $hash"
    }

    Write-Host "Backing up 1.4.1..."
    Copy-Item "C:\EYERING\eyering_server.py" "C:\EYERING\eyering_server.py.bak_141" -Force

    Write-Host "Stopping old eyering_server.py..."
    $procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*eyering_server.py*" -and $_.Name -like "python*" }
    foreach ($p in $procs) {
        Write-Host "Stopping PID $($p.ProcessId): $($p.CommandLine)"
        Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2

    Write-Host "Swapping eyering_server.py..."
    Move-Item "C:\EYERING\eyering_server_new.py" "C:\EYERING\eyering_server.py" -Force
    "on" | Set-Content "C:\EYERING\audio_on.txt" -Encoding ASCII

    Write-Host "Starting new server..."
    Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "cd /d C:\EYERING && call start_eyering_server.bat" -WorkingDirectory "C:\EYERING"
    Write-Host "DEPLOY_15_DONE"
} catch {
    Write-Host "DEPLOY_15_ERROR: $_"
} finally {
    Stop-Transcript
}
