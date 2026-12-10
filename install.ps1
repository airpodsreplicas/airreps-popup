# One-shot installer + launcher for airreps-popup (Windows / PowerShell).
# Usage: irm https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.ps1 | iex
# Safe to re-run: reuses the folder and venv, pulls the latest code.

try {
    # Old Windows PowerShell needs TLS 1.2 explicitly for GitHub.
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

    $ErrorActionPreference = 'Stop'

    $home_dir = if ($HOME) { $HOME } else { $env:USERPROFILE }
    $Dest = if ($env:AIRREPS_POPUP_DIR) { $env:AIRREPS_POPUP_DIR } else { Join-Path $home_dir '.airreps-popup' }
    $Repo = 'https://github.com/airpodsreplicas/airreps-popup.git'
    $Zip = 'https://github.com/airpodsreplicas/airreps-popup/archive/refs/heads/main.zip'

    function Find-Python {
        foreach ($cmd in @('py -3', 'python', 'python3')) {
            $parts = $cmd -split ' '
            if (-not (Get-Command $parts[0] -ErrorAction SilentlyContinue)) { continue }
            $extra = @($parts | Select-Object -Skip 1)
            try {
                $ver = & $parts[0] @extra '-c' 'import sys;print(sys.version_info[0]*100+sys.version_info[1])' 2>$null
                if ([int]$ver -ge 310) { return $cmd }
            } catch {}
        }
        return $null
    }

    $py = Find-Python
    if (-not $py) {
        Write-Host 'Python 3.10 or newer is required.' -ForegroundColor Yellow
        Write-Host 'Install it from https://www.python.org/downloads/ (tick "Add python.exe to PATH"), then re-run.' -ForegroundColor Yellow
        return
    }
    # Build the interpreter invocation without passing a stray empty argument
    # (Windows PowerShell turns a $null arg into an empty string).
    $pyParts = $py -split ' '
    $pyExe = $pyParts[0]
    $pyExtra = @($pyParts | Select-Object -Skip 1)

    if (Test-Path (Join-Path $Dest '.git')) {
        git -C $Dest pull --ff-only 2>$null | Out-Null
    } else {
        if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
        if (Get-Command git -ErrorAction SilentlyContinue) {
            git clone --quiet $Repo $Dest
        } else {
            $tmp = Join-Path $env:TEMP ("airreps-popup-" + [guid]::NewGuid())
            Invoke-WebRequest -UseBasicParsing -Uri $Zip -OutFile "$tmp.zip"
            Expand-Archive -Path "$tmp.zip" -DestinationPath $tmp
            Move-Item (Join-Path $tmp 'airreps-popup-main') $Dest
            Remove-Item -Recurse -Force $tmp, "$tmp.zip"
        }
    }

    $venv = Join-Path $Dest '.venv'
    if (-not (Test-Path $venv)) { & $pyExe @pyExtra -m venv $venv }

    # Windows venvs use Scripts\, POSIX (pwsh on mac/Linux) uses bin/.
    $venvPy = if (Test-Path (Join-Path $venv 'Scripts\python.exe')) {
        Join-Path $venv 'Scripts\python.exe'
    } else {
        Join-Path $venv 'bin/python'
    }
    $venvPip = if (Test-Path (Join-Path $venv 'Scripts\pip.exe')) {
        Join-Path $venv 'Scripts\pip.exe'
    } else {
        Join-Path $venv 'bin/pip'
    }

    & $venvPy -m pip install --quiet --upgrade pip
    & $venvPip install --quiet -e $Dest

    # Arguments work with `& script.ps1 off`. For the `irm | iex` form (which
    # can't pass args), set $env:AIRREPS_POPUP_CMD instead.
    $popupArgs = @($args)
    if ($popupArgs.Count -eq 0 -and $env:AIRREPS_POPUP_CMD) {
        $popupArgs = $env:AIRREPS_POPUP_CMD -split ' '
    }

    & $venvPy -m airreps_popup @popupArgs
} catch {
    Write-Host ''
    Write-Host ('Error: ' + $_.Exception.Message) -ForegroundColor Red
}

# Keep the window open when run by double-click / right-click so the output is
# readable. Skipped when stdin is not interactive.
if ([Environment]::UserInteractive) {
    Write-Host ''
    Read-Host 'Press Enter to close' | Out-Null
}
