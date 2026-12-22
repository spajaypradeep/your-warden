param(
    [ValidateSet("dev", "preview")]
    [string]$Mode = "dev",
    [switch]$Stop,
    [switch]$Demo
)

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$stateDirectory = Join-Path $projectRoot ".your-warden"
$stateFile = Join-Path $stateDirectory (if ($Demo) { "phase8-demo-launcher.json" } else { "phase8-launcher.json" })
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$frontend = Join-Path $projectRoot "frontend"

function Get-OwnProcess([int]$Id, [string]$StartedAt) {
    $process = Get-Process -Id $Id -ErrorAction SilentlyContinue
    if ($null -eq $process) { return $null }
    if ($process.StartTime.ToUniversalTime().ToString("o") -ne $StartedAt) { return $null }
    return $process
}

if ($Stop) {
    if (!(Test-Path $stateFile)) { Write-Host "No Your Warden launcher state was found."; exit 0 }
    $state = Get-Content $stateFile -Raw | ConvertFrom-Json
    foreach ($entry in @($state.backend, $state.frontend)) {
        $process = Get-OwnProcess -Id $entry.id -StartedAt $entry.started_at
        if ($null -ne $process) { Stop-Process -Id $process.Id; Write-Host "Stopped Your Warden child process $($process.Id)." }
    }
    Remove-Item -LiteralPath $stateFile -Force
    exit 0
}

if (!(Test-Path $python)) { throw "Python virtual environment was not found: $python" }
if (!(Test-Path (Join-Path $frontend "node_modules"))) { throw "Frontend dependencies are missing. Run: cd frontend; npm install" }
if (Test-Path $stateFile) { throw "A launcher state file already exists. Use .\start-warden.ps1 -Stop after confirming those are Your Warden processes." }

New-Item -ItemType Directory -Force -Path $stateDirectory | Out-Null
$backendLog = Join-Path $stateDirectory "phase8-backend.log"
$frontendLog = Join-Path $stateDirectory "phase8-frontend.log"
$dataDirectory = Join-Path $stateDirectory (if ($Demo) { "dashboard-demo-state" } else { "dashboard-state" })
$env:WARDEN_V2_DATA_DIR = $dataDirectory
if ($Demo) { $env:WARDEN_V2_DEMO_MODE = "1" } else { Remove-Item Env:WARDEN_V2_DEMO_MODE -ErrorAction SilentlyContinue }

if (!$Demo -and !(Test-Path (Join-Path $dataDirectory ".your-warden\dashboard_auth.json"))) {
    Write-Host "First-time setup is required before dashboard sign-in: .\.venv\Scripts\warden.exe auth setup"
}

$backend = Start-Process -FilePath $python -ArgumentList "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8001" -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput $backendLog -RedirectStandardError "$backendLog.err" -PassThru
$frontendArguments = if ($Mode -eq "preview") { @("run", "preview") } else { @("run", "dev") }
$frontend = Start-Process -FilePath "npm.cmd" -ArgumentList $frontendArguments -WorkingDirectory $frontend -WindowStyle Hidden -RedirectStandardOutput $frontendLog -RedirectStandardError "$frontendLog.err" -PassThru

$state = @{ backend = @{ id = $backend.Id; started_at = $backend.StartTime.ToUniversalTime().ToString("o") }; frontend = @{ id = $frontend.Id; started_at = $frontend.StartTime.ToUniversalTime().ToString("o") }; mode = $Mode } | ConvertTo-Json
$state | Set-Content -LiteralPath $stateFile -Encoding utf8
 $uiUrl = if ($Mode -eq "preview") { "http://127.0.0.1:4173/" } else { "http://127.0.0.1:5173/" }
Write-Host "Your Warden is starting locally. Open $uiUrl"
if ($Demo) { Write-Host "DEMO MODE uses isolated synthetic Northstar state; normal records and credentials are not loaded." }
Write-Host "Logs: $backendLog and $frontendLog"
Write-Host "Stop only these launcher-created processes with: .\start-warden.ps1 -Stop"
Start-Process $uiUrl
