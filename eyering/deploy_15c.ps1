$ErrorActionPreference = "Stop"
Start-Transcript -Path "C:\EYERING\deploy15c.log" -Force
try {
    $u = "https://raw.githubusercontent.com/jinchul631-dot/jinchul631-dot.github.io/2f3817bc507d8f3b2a5ee170436f875501123842/eyering/eyering_server_15.py"
    Invoke-WebRequest -UseBasicParsing $u -OutFile "C:\EYERING\eyering_server_new.py"
    $sz = (Get-Item "C:\EYERING\eyering_server_new.py").Length
    if ($sz -ne 155797) { throw "Unexpected size: $sz" }
    $hash = (Get-FileHash "C:\EYERING\eyering_server_new.py" -Algorithm SHA256).Hash.ToLower()
    if ($hash -ne "266729a29c9f431622e27394787c5896fca485b1fb4d9397d4a966376107142f") { throw "Bad SHA: $hash" }
    $procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*eyering_server.py*" -and $_.Name -like "python*" }
    foreach ($p in $procs) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 2
    Move-Item "C:\EYERING\eyering_server_new.py" "C:\EYERING\eyering_server.py" -Force
    "on" | Set-Content "C:\EYERING\audio_on.txt" -Encoding ASCII
    Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "cd /d C:\EYERING && call start_eyering_server.bat" -WorkingDirectory "C:\EYERING"
    Write-Host "DEPLOY_15C_DONE"
} catch {
    Write-Host "DEPLOY_15C_ERROR: $_"
} finally {
    Stop-Transcript
}
