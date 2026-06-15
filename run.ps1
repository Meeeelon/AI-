$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $project ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Virtual environment not found. Run the setup commands in README.md first."
}

Set-Location -LiteralPath $project
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
