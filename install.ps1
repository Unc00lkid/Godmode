
    
  
# GODMODE installer for Windows 10/11 (PowerShell).
# Installs into %LOCALAPPDATA%\godmode and creates a command launcher.
# No Administrator rights required.

$ErrorActionPreference = "Stop"

$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA "godmode"
$BinDir = Join-Path $env:LOCALAPPDATA "godmode-bin"
$Launcher = Join-Path $BinDir "godmode.cmd"

Write-Host "GODMODE: Windows installation" -ForegroundColor Green

# Locate Python 3.
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command py -ErrorAction SilentlyContinue
}
if (-not $python) {
    Write-Host "ERROR: Python 3 was not found." -ForegroundColor Red
    Write-Host "Install Python 3.9+ from https://www.python.org/downloads/."
    Write-Host "During installation, enable 'Add Python to PATH'."
    exit 1
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null

# Copy application files.
Write-Host "Copying GODMODE to $InstallDir ..."
Get-ChildItem -Path $SourceDir -Exclude ".venv", "__pycache__", ".git" |
    Copy-Item -Destination $InstallDir -Recurse -Force

# Create an isolated virtual environment if it does not exist.
$VenvDir = Join-Path $InstallDir ".venv"
if (-not (Test-Path (Join-Path $VenvDir "Scripts\python.exe"))) {
    Write-Host "Creating virtual environment..."
    & $python.Source -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Could not create the virtual environment." -ForegroundColor Red
        exit 1
    }
}

# Install dependencies. Do not try to self-upgrade pip.
$PythonExe = Join-Path $VenvDir "Scripts\python.exe"
$Requirements = Join-Path $InstallDir "requirements.txt"
if (-not (Test-Path $Requirements)) {
    Write-Host "ERROR: requirements.txt was not found in $InstallDir." -ForegroundColor Red
    exit 1
}

Write-Host "Installing dependencies..."
& $PythonExe -m pip install -r $Requirements
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Dependency installation failed." -ForegroundColor Red
    exit 1
}

# ASCII-only launcher: resolve the user profile through LOCALAPPDATA at runtime.
# This avoids corrupting Cyrillic/non-ASCII usernames in a .cmd file.
$LauncherContent = @'
@echo off
set "GODMODE_ROOT=%LOCALAPPDATA%\godmode"
"%GODMODE_ROOT%\.venv\Scripts\python.exe" "%GODMODE_ROOT%\godmode\main.py" %*
'@
[System.IO.File]::WriteAllText($Launcher, $LauncherContent + "`r`n", [System.Text.Encoding]::ASCII)

# Add launcher directory to the user's PATH (idempotently).
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$pathEntries = @($userPath -split ';' | Where-Object { $_ })
if ($pathEntries -notcontains $BinDir) {
    $newUserPath = (@($pathEntries) + $BinDir) -join ';'
    [Environment]::SetEnvironmentVariable("Path", $newUserPath, "User")
}

# Update this PowerShell process too, so command works immediately.
$currentPathEntries = @($env:Path -split ';' | Where-Object { $_ })
if ($currentPathEntries -notcontains $BinDir) {
    $env:Path = (@($currentPathEntries) + $BinDir) -join ';'
}

# Verify launcher targets.
$MainPy = Join-Path $InstallDir "godmode\main.py"
if (-not (Test-Path $PythonExe)) {
    Write-Host "ERROR: Python executable is missing: $PythonExe" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $MainPy)) {
    Write-Host "ERROR: GODMODE entry point was not found: $MainPy" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "GODMODE was installed successfully." -ForegroundColor Green
Write-Host "Install directory: $InstallDir"
Write-Host "Launcher: $Launcher"
Write-Host "The launcher directory has been added to your user PATH."
Write-Host ""
Write-Host "Run the program with:"
Write-Host "  godmode" -ForegroundColor Cyan
Write-Host ""
Write-Host "If the command is not recognized in another terminal, close it and open a new one."

