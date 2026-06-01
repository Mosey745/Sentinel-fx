Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$BackendLog = Join-Path $Root "backend.log"
$BackendErr = Join-Path $Root "backend.err.log"
$FrontendLog = Join-Path $Root "frontend.log"
$FrontendErr = Join-Path $Root "frontend.err.log"

function Stop-PortProcess([int]$Port) {
    $processId = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty OwningProcess
    if ($processId) {
        Stop-Process -Id $processId -Force
    }
}

Stop-PortProcess 8000
Stop-PortProcess 5173

Start-Process -FilePath (Join-Path $Root ".venv\Scripts\python.exe") `
    -ArgumentList "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000" `
    -WorkingDirectory $Root `
    -WindowStyle Hidden `
    -RedirectStandardOutput $BackendLog `
    -RedirectStandardError $BackendErr

Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev", "--", "--host", "0.0.0.0" `
    -WorkingDirectory (Join-Path $Root "frontend") `
    -WindowStyle Hidden `
    -RedirectStandardOutput $FrontendLog `
    -RedirectStandardError $FrontendErr

Start-Sleep -Seconds 6

$ip = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.IPAddress -notlike "127.*" -and $_.InterfaceAlias -notmatch "Loopback" } |
    Sort-Object InterfaceMetric |
    Select-Object -First 1 -ExpandProperty IPAddress

Write-Output "Backend:  http://localhost:8000/api/v1/health"
Write-Output "Frontend: http://localhost:5173"
if ($ip) {
    Write-Output "Phone:    http://$ip`:5173"
}
