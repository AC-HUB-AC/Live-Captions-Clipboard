param(
    [string]$Python
)

$ErrorActionPreference = "Stop"
$AppRoot = Split-Path -Parent $PSScriptRoot
$VenvDir = Join-Path $AppRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

Set-Location $AppRoot

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,

        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$Arguments
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $($Arguments -join ' ')"
    }
}

function Test-Python {
    param([string]$Executable)
    if (-not $Executable) {
        return $false
    }
    try {
        & $Executable -B -c "import sys; print(sys.executable)" | Out-Null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

function Resolve-Python {
    param([string]$Requested)
    if (Test-Python $Requested) {
        return $Requested
    }

    $registryPath = "HKCU:\Software\Python\PythonCore\3.11\InstallPath"
    try {
        $registered = (Get-ItemProperty -Path $registryPath -ErrorAction Stop).ExecutablePath
        if (Test-Python $registered) {
            return $registered
        }
    } catch {
    }

    $candidates = @(
        "python",
        "py"
    )
    foreach ($candidate in $candidates) {
        if (Test-Python $candidate) {
            return $candidate
        }
    }

    throw "No usable Python executable was found. Pass one explicitly, for example: .\scripts\setup.ps1 -Python C:\Path\To\python.exe"
}

$Python = Resolve-Python $Python

if ((Test-Path $VenvPython) -and -not (Test-Python $VenvPython)) {
    Write-Warning "Existing virtual environment is broken. Recreating: $VenvDir"
    Remove-Item -LiteralPath $VenvDir -Recurse -Force
}

if (-not (Test-Path $VenvPython)) {
    Invoke-Native $Python -m venv $VenvDir
}

Invoke-Native $VenvPython -m pip install --upgrade pip
Invoke-Native $VenvPython -m pip install -r (Join-Path $AppRoot "requirements.txt")

Write-Host "Live Captions Clipboard setup complete."
Write-Host "Python: $VenvPython"
Write-Host "ASR: Windows Live Captions via UI Automation"
