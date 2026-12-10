# One-shot installer + launcher for airreps-popup (Windows / PowerShell).
# Usage: irm https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.ps1 | iex
# Installs Python automatically if it's missing, then runs the tool.

try {
    # Old Windows PowerShell needs TLS 1.2 explicitly for GitHub / python.org.
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

    $ErrorActionPreference = 'Stop'

    $home_dir = if ($HOME) { $HOME } else { $env:USERPROFILE }
    $tmp_dir = if ($env:TEMP) { $env:TEMP } else { [IO.Path]::GetTempPath() }
    $Dest = if ($env:AIRREPS_POPUP_DIR) { $env:AIRREPS_POPUP_DIR } else { Join-Path $home_dir '.airreps-popup' }
    $Repo = 'https://github.com/airpodsreplicas/airreps-popup.git'
    $Zip = 'https://github.com/airpodsreplicas/airreps-popup/archive/refs/heads/main.zip'

    # Resolve a python.exe 3.10+ to a full path, or $null.
    function Resolve-Python {
        $candidates = @()
        $py = Get-Command py -ErrorAction SilentlyContinue
        if ($py) {
            try { $candidates += (& $py.Source -3 -c 'import sys;print(sys.executable)' 2>$null) } catch {}
        }
        foreach ($name in @('python', 'python3')) {
            $c = Get-Command $name -ErrorAction SilentlyContinue
            if ($c) {
                try { $candidates += (& $c.Source -c 'import sys;print(sys.executable)' 2>$null) } catch {}
            }
        }
        $globs = @(
            "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe",
            "$env:ProgramFiles\Python3*\python.exe"
        )
        foreach ($g in $globs) { $candidates += (Get-ChildItem $g -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }) }
        foreach ($path in $candidates) {
            if ($path -and (Test-Path $path)) {
                try {
                    $ver = & $path -c 'import sys;print(sys.version_info[0]*100+sys.version_info[1])' 2>$null
                    if ([int]$ver -ge 310) { return $path }
                } catch {}
            }
        }
        return $null
    }

    function Install-Python {
        # Prefer winget (non-interactive, no UAC prompt on modern Windows).
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            Write-Host 'Python not found — installing it via winget (this takes a minute)…'
            try {
                winget install -e --id Python.Python.3.12 --silent `
                    --accept-package-agreements --accept-source-agreements | Out-Null
            } catch {}
            if (-not (Resolve-Python)) {
                try {
                    winget install -e --id Python.Python.3.13 --silent `
                        --accept-package-agreements --accept-source-agreements | Out-Null
                } catch {}
            }
        }
        if (-not (Resolve-Python)) {
            $arch = if ("$env:PROCESSOR_ARCHITECTURE" -eq 'ARM64') { 'arm64' } else { 'amd64' }
            $ver = '3.12.7'
            $url = "https://www.python.org/ftp/python/$ver/python-$ver-$arch.exe"
            $exe = Join-Path $tmp_dir "python-$ver-$arch.exe"
            Write-Host 'Downloading Python installer…'
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $exe
            Write-Host 'Installing Python (per-user, no admin needed)…'
            Start-Process -FilePath $exe -Wait -ArgumentList `
                '/quiet','InstallAllUsers=0','PrependPath=1','Include_test=0','Include_launcher=1'
        }
    }

    $py = Resolve-Python
    if (-not $py) {
        Install-Python
        # Refresh PATH in this session so a fresh install is usable immediately.
        $env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' +
            [Environment]::GetEnvironmentVariable('Path','Machine')
        $py = Resolve-Python
    }
    if (-not $py) {
        Write-Host 'Python install did not succeed.' -ForegroundColor Yellow
        Write-Host 'Install it manually from https://www.python.org/downloads/ then re-run.' -ForegroundColor Yellow
        return
    }
    Write-Host "Using Python: $py"

    if (Test-Path (Join-Path $Dest '.git')) {
        git -C $Dest pull --ff-only 2>$null | Out-Null
    } else {
        if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
        if (Get-Command git -ErrorAction SilentlyContinue) {
            git clone --quiet $Repo $Dest
        } else {
            $tmp = Join-Path $tmp_dir ("airreps-popup-" + [guid]::NewGuid())
            Invoke-WebRequest -UseBasicParsing -Uri $Zip -OutFile "$tmp.zip"
            Expand-Archive -Path "$tmp.zip" -DestinationPath $tmp
            Move-Item (Join-Path $tmp 'airreps-popup-main') $Dest
            Remove-Item -Recurse -Force $tmp, "$tmp.zip"
        }
    }

    $venv = Join-Path $Dest '.venv'
    if (-not (Test-Path $venv)) { & $py -m venv $venv }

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
