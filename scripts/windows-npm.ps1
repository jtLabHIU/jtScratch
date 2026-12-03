# Run a selected npm command with the Windows Node.js environment.
param (
    [Parameter(Mandatory = $true)]
    [string]$Directory,
    [Parameter(Mandatory = $true)]
    [ValidateSet('install', 'clean', 'fetch', 'compile', 'package', 'start')]
    [string]$Action,
    [ValidatePattern('^jtScratch-start-[a-zA-Z0-9]+$')]
    [string]$StartToken
)

$ErrorActionPreference = 'Stop'
try {
    . (Join-Path $PSScriptRoot 'windows-environment.ps1')
    Update-EnvironmentFromRegistry
    $npm = Get-Command 'npm.cmd' -CommandType Application -ErrorAction SilentlyContinue
    if ($null -eq $npm) {
        throw 'Windows npm is not available. Run jtScratch install first.'
    }

    # Serialize lifecycle scripts so concurrent native packages do not race on prebuild caches.
    $npmArgs = @(switch ($Action) {
        'install' { @('install', '--foreground-scripts') }
        'clean' { @('run', 'clean') }
        'fetch' { @('run', 'fetch') }
        'compile' { @('run', 'compile') }
        'start' {
            if ($StartToken) { @('start', '--', "--jtScratch-start=$StartToken") }
            else { @('start') }
        }
    })
    Push-Location -LiteralPath $Directory
    try {
        if ($Action -eq 'package') {
            & (Join-Path $Directory 'node_modules\.bin\electron-builder.cmd') --win nsis --x64 --publish never
        }
        else {
            & $npm.Source @npmArgs
        }
        $status = $LASTEXITCODE
    }
    finally {
        Pop-Location
    }
    exit $status
}
catch {
    [Console]::Error.WriteLine("Error: $($_.Exception.Message)")
    exit 1
}
