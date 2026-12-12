<#
.SYNOPSIS
    Automated setup for Neon AI Data Scientist Factory (v0.9.0) + Pixel Agents on Windows.
.EXAMPLE
    .\scripts\setup_agents.ps1 -WithPixelAgents
    .\scripts\setup_agents.ps1 -Airgap -NpmRegistry "https://npm.bank.internal"
#>

param(
    [switch]$WithPixelAgents,
    [switch]$Airgap,
    [switch]$SkipPip,
    [string]$NpmRegistry = "",
    [string]$VsixPath = ""
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $RootDir

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " Neon AI Data Scientist Factory v0.9.0 — Windows Agent Setup" -ForegroundColor Cyan
Write-Host " Root: $RootDir" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

# 1. Validate Python 3.11+ (<3.14)
Write-Host "[1/6] Checking Python version..." -ForegroundColor Blue
$pyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pyCmd) { throw "Python not found in PATH. Please install Python 3.11 - 3.13." }
$pyCheck = & python -c "import sys; print(int((3,11) <= sys.version_info[:2] < (3,14)))"
if ($pyCheck.Trim() -ne "1") {
    $pyVer = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
    throw "Unsupported Python $pyVer. Required: >=3.11 and <3.14."
}
Write-Host "[OK] Python verified." -ForegroundColor Green

# 2. Virtualenv & Package
if (-not $SkipPip) {
    Write-Host "[2/6] Preparing virtual environment (.venv)..." -ForegroundColor Blue
    if (-not (Test-Path ".venv")) {
        & python -m venv .venv
    }
    $venvPy = Join-Path $RootDir ".venv\Scripts\python.exe"
    if ($Airgap) {
        Write-Host "[WARN] -Airgap enabled: skipping public PyPI download. Install local wheels separately." -ForegroundColor Yellow
    } else {
        & $venvPy -m pip install --upgrade pip | Out-Null
        & $venvPy -m pip install -e ".[dev]"
        Write-Host "[OK] Installed neon-ds-factory into .venv." -ForegroundColor Green
    }
} else {
    $venvPy = "python"
    Write-Host "[WARN] Skipping pip installation (-SkipPip)." -ForegroundColor Yellow
}

# 3. Directory structure
Write-Host "[3/6] Ensuring .neon/ and .pixel-agents/ directories..." -ForegroundColor Blue
$dirs = @(
    ".neon\runs",
    ".neon\holdout",
    ".neon\graph",
    ".neon\knowledge\1_projects",
    ".neon\knowledge\2_areas",
    ".neon\knowledge\3_resources\tutorials",
    ".neon\knowledge\3_resources\how_to_guides",
    ".neon\knowledge\3_resources\reference",
    ".neon\knowledge\3_resources\explanation",
    ".neon\knowledge\4_archives",
    ".pixel-agents"
)
foreach ($d in $dirs) {
    New-Item -ItemType Directory -Force -Path $d | Out-Null
}
Write-Host "[OK] Directory structure ready." -ForegroundColor Green

# 4. Verify .claude/settings.json security hooks
Write-Host "[4/6] Verifying security hooks in .claude/settings.json..." -ForegroundColor Blue
$settingsRaw = Get-Content ".claude\settings.json" -Raw
if (($settingsRaw -notmatch "pre_tool_guard\.py") -or ($settingsRaw -notmatch "post_tool_audit\.py")) {
    throw "Security hooks pre_tool_guard.py / post_tool_audit.py missing from .claude/settings.json!"
}
Write-Host "[OK] PreToolUse/PostToolUse hooks verified." -ForegroundColor Green

# 5. Sync 6 agents
Write-Host "[5/6] Syncing 6 Claude Code agents to Antigravity (.agent/agents/)..." -ForegroundColor Blue
& $venvPy scripts\sync_agent_runtimes.py
Write-Host "[OK] Dual-runtime agent sync completed." -ForegroundColor Green

# 6. Pixel Agents setup
Write-Host "[6/6] Checking Pixel Agents..." -ForegroundColor Blue
if ($VsixPath -ne "") {
    if (Get-Command code -ErrorAction SilentlyContinue) {
        & code --install-extension $VsixPath
        Write-Host "[OK] Pixel Agents VS Code extension installed from $VsixPath." -ForegroundColor Green
    } else {
        Write-Host "[WARN] 'code' CLI not found; install $VsixPath manually in VS Code." -ForegroundColor Yellow
    }
}

if ($WithPixelAgents) {
    $nodeCmd = Get-Command node -ErrorAction SilentlyContinue
    if (-not $nodeCmd) { throw "Node.js 20+ required for Pixel Agents Standalone CLI." }
    $nodeVer = (& node -v).TrimStart("v")
    $nodeMajor = [int]($nodeVer.Split(".")[0])
    if ($nodeMajor -lt 20) { throw "Node.js v$nodeVer is too old. Required: Node.js >= 20." }

    if ($Airgap -and ($NpmRegistry -eq "")) {
        Write-Host "[WARN] -Airgap without -NpmRegistry: skipping public npm install." -ForegroundColor Yellow
    } else {
        if ($NpmRegistry -ne "") {
            & npm install --global pixel-agents --registry $NpmRegistry
        } else {
            & npm install --global pixel-agents
        }
        Write-Host "[OK] Pixel Agents CLI installed. Start via: pixel-agents --host 127.0.0.1 --port 3100" -ForegroundColor Green
    }
}

# Diagnostics & Unit Tests
$env:PYTHONPATH = "src"
Write-Host "Running neon_doctor.py..." -ForegroundColor Blue
& $venvPy scripts\neon_doctor.py
Write-Host "Running unit tests..." -ForegroundColor Blue
& $venvPy -m unittest discover -s tests -v

Write-Host "`n[DONE] Setup Neon AI Data Scientist Factory + Pixel Agents complete!" -ForegroundColor Green
