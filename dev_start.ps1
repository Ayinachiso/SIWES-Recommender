# =============================================================================
# dev_start.ps1 , single-command launcher for the SIWES dev stack.
#
# Run with:
#   .\dev_start.ps1
#
# Design notes:
#   * Child PowerShell windows are spawned with -ExecutionPolicy Bypass so
#     they can run regardless of the machine's policy default (the most
#     common cause of "child window does nothing").
#   * The backend window calls the venv's uvicorn.exe DIRECTLY rather than
#     activating the venv. Activation can silently fail on Restricted
#     policies; a direct path call cannot.
#   * Backend stdout/stderr is also tee'd to dev_backend.log in the project
#     root, so if the child window vanishes or scrolls past an error, we
#     can still inspect the log.
#   * Health-check loop is 60s, not 20, because first-cold-start in a fresh
#     Python process loads sklearn + pydantic + sqlalchemy + the model
#     pickle, which can take 30s+ on the first run after a reboot.
# =============================================================================

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
$venvUvicorn = Join-Path $projectRoot ".venv\Scripts\uvicorn.exe"
$venvPython  = Join-Path $projectRoot ".venv\Scripts\python.exe"
$backendLog  = Join-Path $projectRoot "dev_backend.log"

Write-Host "SIWES dev launcher" -ForegroundColor Cyan
Write-Host "  project root : $projectRoot" -ForegroundColor DarkGray
Write-Host "  venv uvicorn : $venvUvicorn" -ForegroundColor DarkGray

# --- pre-flight: confirm venv binaries exist ---------------------------------
if (-not (Test-Path $venvUvicorn)) {
    Write-Host ""
    Write-Host "ERROR: uvicorn.exe not found at $venvUvicorn" -ForegroundColor Red
    Write-Host "  The Python virtual environment is missing or incomplete." -ForegroundColor Red
    Write-Host "  Fix: run this in the project root, then try again:" -ForegroundColor Yellow
    Write-Host "    python -m venv .venv" -ForegroundColor Yellow
    Write-Host "    .\.venv\Scripts\Activate.ps1" -ForegroundColor Yellow
    Write-Host "    pip install -r requirements.txt" -ForegroundColor Yellow
    exit 1
}

# --- 1. clean up orphaned processes ------------------------------------------
Write-Host ""
Write-Host "[1/4] Cleaning up any orphaned dev processes..." -ForegroundColor Yellow
$killed = 0
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
  Where-Object {
    ($_.Name -like "python*"   -and $_.CommandLine -like "*uvicorn*app.main*") -or
    ($_.Name -like "uvicorn*") -or
    ($_.Name -like "node*"     -and $_.CommandLine -like "*vite*")
  } |
  ForEach-Object {
    try {
        Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop
        $killed++
    } catch { }
  }
if ($killed -gt 0) {
    Write-Host "      stopped $killed stale process(es)" -ForegroundColor DarkGray
} else {
    Write-Host "      nothing to clean up" -ForegroundColor DarkGray
}

# Truncate the backend log so old errors don't confuse us.
"" | Set-Content -Path $backendLog -Encoding utf8

# --- 2. start the FastAPI backend in its own window --------------------------
Write-Host ""
Write-Host "[2/4] Starting FastAPI backend on http://localhost:8000 ..." -ForegroundColor Yellow

# The child shell:
#   * cd to project root,
#   * tee output to dev_backend.log,
#   * run uvicorn via the venv's binary directly (no activation step).
$backendCmd = @"
`$Host.UI.RawUI.WindowTitle = 'SIWES backend'
# Uvicorn writes its INFO log lines to stderr. PowerShell's default behaviour
# is to treat any native-command stderr as an error record and surface it red,
# even though everything is fine. We flip these two prefs off so the merged
# output stream is treated as plain text. The log file still captures it all.
`$PSNativeCommandUseErrorActionPreference = `$false
`$ErrorActionPreference = 'Continue'
cd '$projectRoot'
Write-Host 'SIWES backend (uvicorn) - logging to dev_backend.log' -ForegroundColor Cyan
& '$venvUvicorn' app.main:app --reload *>&1 | Tee-Object -FilePath '$backendLog'
Write-Host ''
Write-Host 'Backend process ended. Press Enter to close.' -ForegroundColor Yellow
Read-Host | Out-Null
"@
Start-Process powershell -ArgumentList @(
    "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $backendCmd
)

# --- 3. start the Vite frontend in its own window ----------------------------
Write-Host ""
Write-Host "[3/4] Starting Vite frontend (it will pick the first free port)..." -ForegroundColor Yellow
$frontendCmd = @"
`$Host.UI.RawUI.WindowTitle = 'SIWES frontend'
cd '$projectRoot\frontend'
Write-Host 'SIWES frontend (Vite)' -ForegroundColor Cyan
npm run dev
Write-Host ''
Write-Host 'Frontend process ended. Press Enter to close.' -ForegroundColor Yellow
Read-Host | Out-Null
"@
Start-Process powershell -ArgumentList @(
    "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $frontendCmd
)

# --- 4. wait for the backend to come up, then open the browser ---------------
Write-Host ""
Write-Host "[4/4] Waiting for backend to be reachable (up to 60s)..." -ForegroundColor Yellow
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "http://localhost:8000/" -TimeoutSec 1 -UseBasicParsing -ErrorAction Stop
        if ($r.StatusCode -eq 200) {
            $ready = $true
            Write-Host "      ready after $($i + 1)s" -ForegroundColor Green
            break
        }
    } catch { }
}
if (-not $ready) {
    Write-Host ""
    Write-Host "Backend did not respond after 60s." -ForegroundColor Red
    Write-Host "Diagnostic:" -ForegroundColor Yellow
    Write-Host "  1. Check the 'SIWES backend' window for a Python traceback." -ForegroundColor Yellow
    Write-Host "  2. Or read the log: Get-Content '$backendLog' -Tail 50" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Last 40 lines of $backendLog :" -ForegroundColor DarkGray
    if (Test-Path $backendLog) {
        Get-Content $backendLog -Tail 40 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
    } else {
        Write-Host "  (no log file written , child shell never started)" -ForegroundColor DarkGray
    }
    exit 1
}

# Frontend may have picked 5173 or 5174 depending on availability. Try a few.
$frontendUrl = $null
foreach ($port in @(5173, 5174, 5175, 5176)) {
    try {
        $r = Invoke-WebRequest -Uri "http://localhost:$port/" -TimeoutSec 1 -UseBasicParsing -ErrorAction Stop
        if ($r.StatusCode -eq 200) {
            $frontendUrl = "http://localhost:$port/"
            break
        }
    } catch { }
}
if (-not $frontendUrl) {
    Start-Sleep -Seconds 3
    $frontendUrl = "http://localhost:5173/"
}

Write-Host ""
Write-Host "Opening $frontendUrl in your default browser..." -ForegroundColor Cyan
Start-Process $frontendUrl

Write-Host ""
