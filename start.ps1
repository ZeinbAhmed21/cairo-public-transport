param(
    [switch]$VerifyOnly,
    [switch]$Offline,
    [switch]$Dashboard
)

if ($VerifyOnly -and $Dashboard) {
    Write-Error "Choose either -VerifyOnly or -Dashboard."
    exit 1
}

Set-Location $PSScriptRoot

# Select one executable at a time. The Windows PATH may contain several Python installations.
$pythonExe = $null
$pythonPrefix = @()
$pythonVersion = $null
$probeWarnings = @()
$candidates = @(
    @{ Name = 'python'; Prefix = @() }
    @{ Name = 'py'; Prefix = @('-3.10') }
)
foreach ($candidate in $candidates) {
    $commands = @(
        Get-Command $candidate.Name -CommandType Application -ErrorAction SilentlyContinue |
            Where-Object { $_.Source -notmatch '(?i)\\Microsoft\\WindowsApps\\' }
    )
    $probeArgs = @($candidate.Prefix) + @('--version')
    foreach ($command in $commands) {
        if (-not (Test-Path $command.Source -PathType Leaf)) {
            $probeWarnings += ('Python candidate was missing: {0}' -f $command.Source)
            continue
        }
        $versionOutput = $null
        $probeExitCode = $null
        try {
            $LASTEXITCODE = 0
            $versionOutput = & $command.Source @probeArgs 2>$null
            $probeExitCode = $LASTEXITCODE
        } catch {
            $probeWarnings += ('Python candidate failed its version probe: {0}' -f $command.Source)
            continue
        }
        $versionText = ($versionOutput -join ' ').Trim()
        $versionMatch = [regex]::Match($versionText, '^Python\s+(\d+\.\d+(?:\.\d+)?)')
        if ($probeExitCode -ne 0 -or -not $versionMatch.Success) {
            $probeWarnings += ('Python candidate did not return a readable version: {0}' -f $command.Source)
            continue
        }
        $pythonExe = $command.Source
        $pythonPrefix = @($candidate.Prefix)
        $pythonVersion = $versionMatch.Groups[1].Value
        break
    }
    if ($pythonExe) { break }
}

if (-not $pythonExe) {
    foreach ($warning in $probeWarnings) { Write-Host ('WARNING: {0}' -f $warning) }
    Write-Host 'ERROR: Python 3.10 is required. Install Python 3.10, then run this script again.'
    exit 1
}

$prefixText = if ($pythonPrefix.Count -gt 0) { ' ' + ($pythonPrefix -join ' ') } else { '' }
Write-Host ('Python runtime: Python {0} via {1}{2}' -f $pythonVersion, $pythonExe, $prefixText)
if ($pythonVersion -notmatch '^3\.10(?:\.|$)') {
    Write-Host ('ERROR: Python 3.10 is required; found Python {0}. No project steps were run.' -f $pythonVersion)
    exit 1
}
foreach ($warning in $probeWarnings) { Write-Host ('WARNING: {0}' -f $warning) }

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
    $installOutput = & $venvPython -m pip install --disable-pip-version-check --no-input --only-binary=:all: -r $requirements 2>&1
    $installExitCode = $LASTEXITCODE
    $installOutput | ForEach-Object { Write-Output $_ }
    if ($installExitCode -ne 0) {
        $installText = $installOutput -join "`n"
        $noWheel = [regex]::Match($installText, '(?im)Could not find a version that satisfies the requirement\s+([^\s(]+)')
        if (-not $noWheel.Success) {
            $noWheel = [regex]::Match($installText, '(?im)No matching distribution found for\s+([^\s(]+)')
        }
        if ($noWheel.Success) {
            Write-Host ('ERROR: No compatible binary wheel for {0} with Python {1}; source builds are disabled.' -f $noWheel.Groups[1].Value, $pythonVersion)
        } else {
            Write-Host ('FAILED: Requirements install exited {0} with Python {1}; the project was not started.' -f $installExitCode, $pythonVersion)
        }
        exit $installExitCode
    }

    & $venvPython -m pip check | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: .venv still has an unsatisfied dependency."
        exit 1
    }
} else {
    Write-Host "Pinned requirements are satisfied in .venv; skipping installation."
}

if ($Dashboard) {
    Write-Host "Starting Cairo Public Transport Dashboard..."
    & $venvPython -m streamlit run dashboard/app.py
    exit $LASTEXITCODE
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
