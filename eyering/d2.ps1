$ErrorActionPreference = "Stop"
Start-Transcript -Path "C:\EYERING\deploy_mci.log" -Force
try {
    $u = "https://raw.githubusercontent.com/jinchul631-dot/jinchul631-dot.github.io/821dc8447e8240dd69a0c46f847b5744a817b848/eyering/eyering_server_15.py"
    Invoke-WebRequest -UseBasicParsing $u -OutFile "C:\EYERING\eyering_server_new.py"
    $sz = (Get-Item "C:\EYERING\eyering_server_new.py").Length
    Write-Host "SIZE=$sz"
    if ($sz -ne 156861) { throw "Bad size: $sz" }
    $procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*eyering_server.py*" -and $_.Name -like "python*" }
    foreach ($p in $procs) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 2
    Move-Item "C:\EYERING\eyering_server_new.py" "C:\EYERING\eyering_server.py" -Force
    "on" | Set-Content "C:\EYERING\audio_on.txt" -Encoding ASCII
    Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "cd /d C:\EYERING && call start_eyering_server.bat" -WorkingDirectory "C:\EYERING"
    Write-Host "ALL_DONE"
} catch {
    Write-Host "ERR: $_"
} finally {
    Stop-Transcript
}
