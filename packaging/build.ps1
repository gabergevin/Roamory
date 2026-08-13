param([switch]$Installer)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Push-Location $repo
try {
    python -m PyInstaller --clean --noconfirm packaging\PhotoTrips.spec
    if ($Installer) {
        $compiler = Get-Command ISCC.exe -ErrorAction Stop
        & $compiler.Source packaging\PhotoTrips.iss
    }
} finally { Pop-Location }
