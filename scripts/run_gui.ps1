param(
    [string]$Python
)

$ErrorActionPreference = "Stop"
$AppRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $AppRoot ".venv\Scripts\python.exe"

if (-not $Python) {
    if (Test-Path $VenvPython) {
        $Python = $VenvPython
    } else {
        $Python = "python"
    }
}

$env:PYTHONPATH = Join-Path $AppRoot "src"
Set-Location $AppRoot
& $Python -m live_caption_clipboard.gui_app
