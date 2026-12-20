param(
    [switch]$VerifyOnly,
    [switch]$Offline
)

Set-Location $PSScriptRoot

# Prefer the Python command on PATH, then try the Python launcher.
$pythonExe = $null
$pythonPrefix = @()
$candidates = @(
    @{ Name = "python"; Prefix = @() }
    @{ Name = "py"; Prefix = @("-3") }
)
foreach ($candidate in $candidates) {
    $command = Get-Command $candidate.Name -CommandType Application -ErrorAction SilentlyContinue
    if (-not $command) { continue }

    $probeArgs = @($candidate.Prefix) + @("--version")
    $versionOutput = & $command.Source @probeArgs 2>$null
    if ($LASTEXITCODE -eq 0 -and $versionOutput -match 'Python\s+3\.(\d+)') {
        if ([int]$Matches[1] -ge 10) {
            $pythonExe = $command.Source
            $pythonPrefix = @($candidate.Prefix)
            break
        }
    }
}

if (-not $pythonExe) {
    Write-Host "ERROR: Python 3.10 or newer was not found. Install Python, then run this script again."
    exit 1
}

$venvPath = Join-Path $PSScriptRoot ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$requirements = Join-Path $PSScriptRoot "requirements.txt"

if (-not (Test-Path $venvPython)) {
    if ($Offline) {
        $requiredPins = @(
            Get-Content $requirements | ForEach-Object {
                $pin = $_.Trim()
                if ($pin -match '^[A-Za-z0-9_.-]+==.+$') { $pin }
            }
        )
        Write-Host "ERROR: Offline mode needs: $($requiredPins -join ', '). Run once without -Offline while connected to install requirements."
        exit 1
    }

    Write-Host "Creating the project virtual environment..."
    $venvArgs = $pythonPrefix + @("-m", "venv", $venvPath)
    & $pythonExe @venvArgs
    if ($LASTEXITCODE -ne 0) {
        $exitCode = $LASTEXITCODE
        Write-Host "FAILED: could not create .venv."
        exit $exitCode
    }
}

# Compare each exact pin with packages installed in this virtual environment.
$missing = @()
$installedJson = & $venvPython -m pip list --format=json 2>$null
if ($LASTEXITCODE -ne 0) {
    $missing += "could not inspect .venv packages"
} else {
    try {
        $installedPackages = ($installedJson -join "`n") | ConvertFrom-Json
        $installed = @{}
        foreach ($package in $installedPackages) {
            $name = $package.name.ToLowerInvariant().Replace("_", "-").Replace(".", "-")
            $installed[$name] = $package.version
        }

        foreach ($line in Get-Content $requirements) {
            $pin = $line.Trim()
            if (-not $pin -or $pin.StartsWith("#")) { continue }
            if ($pin -notmatch '^([A-Za-z0-9_.-]+)==(.+)$') {
                $missing += "unsupported requirement format: $pin"
                continue
            }
            $name = $Matches[1].ToLowerInvariant().Replace("_", "-").Replace(".", "-")
            $version = $Matches[2]
            if (-not $installed.ContainsKey($name) -or $installed[$name] -ne $version) {
                $missing += "$name==$version"
            }
        }
    } catch {
        $missing += "could not verify .venv requirements"
    }
}

if ($missing.Count -gt 0) {
    if ($Offline) {
        Write-Host "ERROR: Offline mode needs: $($missing -join ', '). Run once without -Offline while connected to install requirements."
        exit 1
    }

    Write-Host "Installing missing requirements into .venv..."
    & $venvPython -m pip install --disable-pip-version-check --no-input -r $requirements
    if ($LASTEXITCODE -ne 0) {
        $exitCode = $LASTEXITCODE
        Write-Host "FAILED: requirements could not be installed; the project was not started."
        exit $exitCode
    }

    & $venvPython -m pip check | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: .venv still has an unsatisfied dependency."
        exit 1
    }
} else {
    Write-Host "Pinned requirements are satisfied in .venv; skipping installation."
}

if ($VerifyOnly) {
    Write-Host "Checking saved raw-file hashes only..."
    & $venvPython -m src.phase1 --verify-only
} else {
    Write-Host "Running the full offline Project 5 pipeline..."
    & $venvPython -m src.pipeline
}

$runCode = $LASTEXITCODE
if ($runCode -ne 0) {
    if ($VerifyOnly) {
        Write-Host "FAILED: raw-file hash verification did not pass."
    } else {
        Write-Host "FAILED: Project 5 pipeline exited with code $runCode. Check logs/pipeline.log."
    }
    exit $runCode
}

if ($VerifyOnly) {
    Write-Host "SUCCESS: raw-file hash verification passed."
} else {
    Write-Host "SUCCESS: Project 5 pipeline completed. Log: logs/pipeline.log."
}
