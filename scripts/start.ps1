# Helper script for starting the Scratch Desktop Electron application on Windows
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

$script_name = "start.ps1"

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
            Write-Output "Node.js requirement: $nodeVersion"
            
            # Setup Windows Node.js using nvm if needed.
            $setupScriptPath = Join-Path $addon_dir 'scripts' 'setup-windows-node.ps1'
            & $setupScriptPath -NodeVersion $requiredVersion -SwitchOnly
            if ($LASTEXITCODE -ne 0) {
                throw "Failed to verify Node.js version $requiredVersion"
            }
        }
    }

    # Check representative build outputs; auto-build if missing.
    $build_outputs = @(
        'main',
        'src'
    )
    
    $missing_build_output = $false
    foreach ($output in $build_outputs) {
        $output_path = Join-Path $scratch_desktop_dir $output
        if (-not (Test-Path -LiteralPath $output_path)) {
            $missing_build_output = $true
            break
        }
    }

    if ($missing_build_output) {
        Write-Output "scratch-desktop build output is missing. Building before starting..."
        $build_script = Join-Path $addon_dir 'scripts\build.ps1'
        & $build_script -AddonDir $addon_dir -DesktopDir $scratch_desktop_dir
        if ($LASTEXITCODE -ne 0) {
            throw "scratch-desktop build failed; the Electron application was not started."
        }
    }

    # Change to the desktop repository directory.
    Push-Location $scratch_desktop_dir
    try {
        # Start the scratch-desktop application.
        Write-Output "Starting Scratch Desktop..."
        & $npmCommand.Source start
        if ($LASTEXITCODE -ne 0) {
            throw "scratch-desktop start failed (exit code $LASTEXITCODE)."
        }
    }
    finally {
        Pop-Location
    }

    exit 0
}
# Report startup or build errors to stderr and return a failure exit code.
catch {
    [Console]::Error.WriteLine("Error: $($_.Exception.Message)")
    exit 1
}
