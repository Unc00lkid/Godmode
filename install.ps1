
    
  
# GODMODE installer for Windows 10/11 (PowerShell).
# User-local installation: %LOCALAPPDATA%\godmode + launcher in %LOCALAPPDATA%\godmode-bin.
# No Administrator rights required.

$ErrorActionPreference = "Stop"

$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA "godmode"
$BinDir = Join-Path $env:LOCALAPPDATA "godmode-bin"
$Launcher = Join-Path $BinDir "godmode.cmd"

Write-Host "GODMODE: установка для Windows" -ForegroundColor Green

# Check Python 3.
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command py -ErrorAction SilentlyContinue
}
if (-not $python) {
    Write-Host "ОШИБКА: Python 3 не найден." -ForegroundColor Red
    Write-Host "Установи Python 3.9+ из Microsoft Store или с https://www.python.org/downloads/"
    Write-Host "При установке отметь 'Add Python to PATH'."
    exit 1
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null

# Copy application files.
Write-Host "Копирование GODMODE в $InstallDir ..."
Get-ChildItem -Path $SourceDir -Exclude ".venv", "__pycache__", ".git" |
    Copy-Item -Destination $InstallDir -Recurse -Force

# Create isolated virtual environment.
$VenvDir = Join-Path $InstallDir ".venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "Создание виртуального окружения..."
    & $python.Source -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ОШИБКА: не удалось создать виртуальное окружение." -ForegroundColor Red
        exit 1
    }
}

# Install dependencies.
$PipExe = Join-Path $VenvDir "Scripts\pip.exe"
Write-Host "Установка зависимостей..."
& $PipExe install --upgrade pip
& $PipExe install -r (Join-Path $InstallDir "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    Write-Host "ОШИБКА: не удалось установить зависимости." -ForegroundColor Red
    exit 1
}

# Create launcher.
$PythonExe = Join-Path $VenvDir "Scripts\python.exe"
$MainPy = Join-Path $InstallDir "godmode\main.py"
@"
@echo off
"$PythonExe" "$MainPy" %*
"@ | Set-Content -Path $Launcher -Encoding ASCII

# Add the launcher directory to the user's PATH automatically.
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$pathEntries = @($userPath -split ';' | Where-Object { $_ })
if ($pathEntries -notcontains $BinDir) {
    $newUserPath = if ([string]::IsNullOrWhiteSpace($userPath)) {
        $BinDir
    } else {
        "$userPath;$BinDir"
    }
    [Environment]::SetEnvironmentVariable("Path", $newUserPath, "User")
}

# Also update this PowerShell process so GODMODE can be run immediately.
$currentPathEntries = @($env:Path -split ';' | Where-Object { $_ })
if ($currentPathEntries -notcontains $BinDir) {
    $env:Path = if ([string]::IsNullOrWhiteSpace($env:Path)) {
        $BinDir
    } else {
        "$env:Path;$BinDir"
    }
}

Write-Host ""
Write-Host "GODMODE установлен в $InstallDir" -ForegroundColor Green
Write-Host "Запускатель: $Launcher"
Write-Host "Каталог запуска автоматически добавлен в пользовательский PATH." -ForegroundColor Green
Write-Host ""
Write-Host "Теперь можно запускать программу командой:"
Write-Host "  godmode" -ForegroundColor Cyan
Write-Host ""
Write-Host "Если команда не найдена в другом окне терминала, закрой его и открой заново."

