$ErrorActionPreference = "Stop"

$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $project ".venv\Scripts\python.exe"
$runtime = Join-Path $project ".runtime"
$serverOut = Join-Path $runtime "server.out.log"
$serverErr = Join-Path $runtime "server.err.log"
$tunnelOut = Join-Path $runtime "localhostrun.out.log"
$tunnelErr = Join-Path $runtime "localhostrun.err.log"
$publicUrlFile = Join-Path $runtime "public-url.txt"
$startedServer = $false

if (-not (Test-Path -LiteralPath $python)) {
    throw "Virtual environment not found. Run .\setup.ps1 first."
}

$ssh = Get-Command ssh -ErrorAction SilentlyContinue
if (-not $ssh) {
    throw "Windows OpenSSH Client is required for the temporary public link."
}

New-Item -ItemType Directory -Force -Path $runtime | Out-Null
Remove-Item -LiteralPath $tunnelOut,$tunnelErr,$publicUrlFile `
    -Force -ErrorAction SilentlyContinue

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen `
    -ErrorAction SilentlyContinue
if ($listener) {
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" `
            -TimeoutSec 3
    }
    catch {
        throw "Port 8000 is occupied by another application."
    }
    if ($health.status -ne "ok") {
        throw "The service on port 8000 is not Trust Balance."
    }
}
else {
    Set-Location -LiteralPath $project
    $server = Start-Process `
        -FilePath $python `
        -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000" `
        -WindowStyle Hidden `
        -RedirectStandardOutput $serverOut `
        -RedirectStandardError $serverErr `
        -PassThru
    Set-Content -LiteralPath (Join-Path $runtime "server.pid") -Value $server.Id
    $startedServer = $true

    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" `
                -TimeoutSec 2
            if ($health.status -eq "ok") {
                $ready = $true
                break
            }
        }
        catch {
            Start-Sleep -Milliseconds 500
        }
    }
    if (-not $ready) {
        throw "The web server did not become ready. Check $serverErr"
    }
}

$tunnel = Start-Process `
    -FilePath $ssh.Source `
    -ArgumentList "-T","-o","StrictHostKeyChecking=no",`
        "-o","ServerAliveInterval=30","-o","ExitOnForwardFailure=yes",`
        "-R","80:127.0.0.1:8000","nokey@localhost.run" `
    -WindowStyle Hidden `
    -RedirectStandardOutput $tunnelOut `
    -RedirectStandardError $tunnelErr `
    -PassThru
Set-Content -LiteralPath (Join-Path $runtime "serveo.pid") -Value $tunnel.Id

try {
    $publicUrl = $null
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        $logs = ""
        if (Test-Path -LiteralPath $tunnelOut) {
            $logs += Get-Content -LiteralPath $tunnelOut -Raw
        }
        if (Test-Path -LiteralPath $tunnelErr) {
            $logs += "`n" + (Get-Content -LiteralPath $tunnelErr -Raw)
        }
        $matches = [regex]::Matches(
            $logs,
            "https://[a-z0-9]+\.lhr\.life"
        )
        if ($matches.Count -gt 0) {
            $publicUrl = $matches[$matches.Count - 1].Value
            break
        }
        if ($tunnel.HasExited) {
            throw "Public tunnel stopped unexpectedly. Check $tunnelErr"
        }
        Start-Sleep -Seconds 1
    }

    if (-not $publicUrl) {
        throw "Public URL was not generated. Check $tunnelErr"
    }

    Set-Content -LiteralPath $publicUrlFile -Value $publicUrl
    Write-Host ""
    Write-Host "Public demo is ready:" -ForegroundColor Green
    Write-Host $publicUrl -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Keep this window running. Press Ctrl+C to stop."
    Wait-Process -Id $tunnel.Id
}
finally {
    if ($tunnel -and -not $tunnel.HasExited) {
        Stop-Process -Id $tunnel.Id -Force -ErrorAction SilentlyContinue
    }
    if ($startedServer -and $server -and -not $server.HasExited) {
        Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue
    }
    Remove-Item -LiteralPath `
        (Join-Path $runtime "serveo.pid") `
        -Force -ErrorAction SilentlyContinue
}
