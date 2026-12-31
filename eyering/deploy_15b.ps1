$ErrorActionPreference = "Stop"
Start-Transcript -Path "C:\EYERING\deploy15b.log" -Force
try {
    $ts = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $u = "https://raw.githubusercontent.com/jinchul631-dot/jinchul631-dot.github.io/main/eyering"
    Write-Host "Downloading patched 1.5-audio..."
    Invoke-WebRequest -UseBasicParsing "$u/eyering_server_15.py?v=$ts" -OutFile "C:\EYERING\eyering_server_new.py"
    $sz = (Get-Item "C:\EYERING\eyering_server_new.py").Length
    Write-Host "Downloaded size: $sz"
    if ($sz -ne 155797) {
        throw "Unexpected size: $sz"
    }
    $hash = (Get-FileHash "C:\EYERING\eyering_server_new.py" -Algorithm SHA256).Hash.ToLower()
    Write-Host "SHA256: $hash"
    if ($hash -ne "266729a29c9f431622e27394787c5896fca485b1fb4d9397d4a966376107142f") {
        throw "Unexpected SHA256: $hash"
    }
    $procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*eyering_server.py*" -and $_.Name -like "python*" }
    foreach ($p in $procs) {
        Write-Host "Stopping PID $($p.ProcessId)"
        Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
    Move-Item "C:\EYERING\eyering_server_new.py" "C:\EYERING\eyering_server.py" -Force
    "on" | Set-Content "C:\EYERING\audio_on.txt" -Encoding ASCII
    Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "cd /d C:\EYERING && call start_eyering_server.bat" -WorkingDirectory "C:\EYERING"
    Write-Host "DEPLOY_15B_DONE"
} catch {
    Write-Host "DEPLOY_15B_ERROR: $_"
} finally {
    Stop-Transcript
}
