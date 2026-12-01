# Helper script for building the Scratch Desktop Electron application on Windows
#   in Windows PowerShell
# Copyright (c) 2026 jtLab, Hokkaido Information University
# Contextualized by TANAHASHI, Jiro(aka jtFuruhata) <jt@do-johodai.ac.jp>
# Released under the MIT license
# https://opensource.org/licenses/mit-license.php
#

param (
    [Parameter(Mandatory = $true)]
    [string]$AddonDir,
    [Parameter(Mandatory = $true)]
    [string]$DesktopDir
)

$script_name = "build.ps1"

# Stop on PowerShell errors so the catch block can report failures.
$ErrorActionPreference = 'Stop'

try {
    # Retrieve the addon directory from the parameter.
    if ([string]::IsNullOrWhiteSpace($AddonDir)) {
        throw 'AddonDir parameter is required.'
    }
    
    $addon_dir = $AddonDir
    if (-not (Test-Path -LiteralPath $addon_dir -PathType Container)) {
        throw "Addon directory not found: $addon_dir"
    }

    # Prepare the log file for the build.
    $logs_dir = Join-Path $addon_dir 'logs'
    if (-not (Test-Path -LiteralPath $logs_dir -PathType Container)) {
        New-Item -Path $logs_dir -ItemType Directory -Force | Out-Null
    }
    $log_file = Join-Path $logs_dir 'build_scratch-desktop.log'

    # Create or truncate the log file.
    $null = New-Item -Path $log_file -ItemType File -Force

    # Function to write to both console and log file.
    function Log-Message {
        param([string]$Message)
        Write-Output $Message | Tee-Object -FilePath $log_file -Append
    }

    Log-Message "Build log: $log_file"

    # Locate the scratch-desktop repository.
    $scratch_desktop_dir = $DesktopDir
    if (-not (Test-Path -LiteralPath $scratch_desktop_dir -PathType Container)) {
        throw "scratch-desktop repository not found: $scratch_desktop_dir"
    }

    $package_json = Join-Path $scratch_desktop_dir 'package.json'
    if (-not (Test-Path -LiteralPath $package_json -PathType Leaf)) {
        throw "scratch-desktop package.json not found: $package_json"
    }

    # Refresh the Windows PATH and locate the npm command.
    . (Join-Path $PSScriptRoot 'windows-environment.ps1')
    Update-EnvironmentFromRegistry
    $npmCommand = Get-Command 'npm.cmd' -CommandType Application -ErrorAction SilentlyContinue
    if ($null -eq $npmCommand) {
        throw 'npm is not available. Ensure Node.js is installed and in PATH.'
    }

    # Read the Node.js version requirement from scratch-desktop package.json.
    $packageContent = Get-Content -LiteralPath $package_json -Raw | ConvertFrom-Json
    $nodeVersion = $packageContent.engines.node
    if ([string]::IsNullOrWhiteSpace($nodeVersion)) {
        Write-Warning "Node.js version requirement not specified in scratch-desktop package.json"
    } else {
        # Parse semantic version patterns like ">=18.0.0" or "^18.0.0".
        $versionMatch = [regex]::Match($nodeVersion, '(\d+\.\d+\.\d+|\d+\.\d+|\d+)')
        if ($versionMatch.Success) {
            $requiredVersion = $versionMatch.Groups[1].Value
            Log-Message "Node.js requirement: $nodeVersion"
            
            # Setup Windows Node.js using nvm if needed.
            $setupScriptPath = Join-Path $addon_dir 'scripts' 'setup-windows-node.ps1'
            & $setupScriptPath -NodeVersion $requiredVersion -SwitchOnly
            if ($LASTEXITCODE -ne 0) {
                throw "Failed to verify Node.js version $requiredVersion"
            }
        }
    }

    # Change to the desktop repository directory.
    Push-Location $scratch_desktop_dir
    try {
        # Remove generated files from a previous desktop build.
        Log-Message "Running 'npm run clean'..."
        $output = & $npmCommand.Source run clean 2>&1
        $output | Tee-Object -FilePath $log_file -Append | Out-Host
        if ($LASTEXITCODE -ne 0) {
            throw "scratch-desktop clean failed (exit code $LASTEXITCODE). See $log_file"
        }

        # Fetch the media library needed by the desktop application.
        Log-Message "Running 'npm run fetch'..."
        $output = & $npmCommand.Source run fetch 2>&1
        $output | Tee-Object -FilePath $log_file -Append | Out-Host
        if ($LASTEXITCODE -ne 0) {
            throw "scratch-desktop media library fetch failed (exit code $LASTEXITCODE). See $log_file"
        }

        # Compile the desktop application before packaging it.
        Log-Message "Running 'npm run compile'..."
        $output = & $npmCommand.Source run compile 2>&1
        $output | Tee-Object -FilePath $log_file -Append | Out-Host
        if ($LASTEXITCODE -ne 0) {
            throw "scratch-desktop compile failed (exit code $LASTEXITCODE). See $log_file"
        }

        # Package the Windows x64 application as an NSIS installer without publishing.
        Log-Message "Running electron-builder for Windows x64 NSIS..."
        $electronBuilder = Join-Path $scratch_desktop_dir 'node_modules' '.bin' 'electron-builder.cmd'
        $output = & $electronBuilder --win nsis --x64 --publish never 2>&1
        $output | Tee-Object -FilePath $log_file -Append | Out-Host
        if ($LASTEXITCODE -ne 0) {
            throw "Windows Scratch Desktop build failed (exit code $LASTEXITCODE). See $log_file"
        }

        # Confirm the desktop package was built successfully.
        Log-Message "Windows Scratch Desktop build completed successfully."
    }
    finally {
        Pop-Location
    }

    exit 0
}
# Report build errors to stderr and return a failure exit code.
catch {
    [Console]::Error.WriteLine("Error: $($_.Exception.Message)")
    exit 1
}
