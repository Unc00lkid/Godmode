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

Write-Host ""
Write-Host "GODMODE установлен в $InstallDir" -ForegroundColor Green
Write-Host "Запускатель: $Launcher"
Write-Host ""
Write-Host "Добавь каталог запуска в PATH (PowerShell, один раз):"
Write-Host "  [Environment]::SetEnvironmentVariable('Path', `$env:Path + ';$BinDir', 'User')"
Write-Host ""
Write-Host "Или запускай напрямую:"
Write-Host "  $Launcher"
