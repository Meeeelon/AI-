$ErrorActionPreference = "Stop"

$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$runtime = Join-Path $project ".runtime"
$targets = @(
    @{ File = "serveo.pid"; Names = @("ssh") },
    @{ File = "localtunnel.pid"; Names = @("cmd", "node") },
    @{ File = "tunnel-fresh.pid"; Names = @("cloudflared") },
    @{ File = "tunnel.pid"; Names = @("cloudflared") },
    @{ File = "server.pid"; Names = @("python", "pythonw") },
    @{ File = "launcher.pid"; Names = @("powershell", "pwsh") }
)

foreach ($target in $targets) {
    $pidPath = Join-Path $runtime $target.File
    if (-not (Test-Path -LiteralPath $pidPath)) {
        continue
    }

    $processId = [int](Get-Content -LiteralPath $pidPath -Raw)
    $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
    if ($process -and $target.Names -contains $process.ProcessName) {
        try {
            Stop-Process -Id $processId -Force -ErrorAction Stop
        }
        catch [Microsoft.PowerShell.Commands.ProcessCommandException] {
            # A parent process may have already stopped this child.
        }
    }
    Remove-Item -LiteralPath $pidPath -Force -ErrorAction SilentlyContinue
}

Write-Host "Public demo stopped."
