# Run a selected npm command with the Windows Node.js environment.
param (
    [Parameter(Mandatory = $true)]
    [string]$Directory,
    [Parameter(Mandatory = $true)]
    [ValidateSet('install', 'rebuild-dependencies', 'clean', 'fetch', 'compile', 'package', 'package-dir',
        's3h-package', 'start', 'workspace-start', 's3h-start', 'workspace-build', 'gui-clean', 'gui-dist',
        'gui-register', 'gui-link', 'build-info')]
    [string]$Action,
    [ValidateSet('@scratch/task-herder', '@scratch/scratch-storage', '@scratch/scratch-svg-renderer',
        '@scratch/scratch-paint', '@scratch/scratch-render', '@scratch/scratch-vm', '@scratch/scratch-gui')]
    [string]$Workspace,
    [ValidatePattern('^jtScratch-start-[a-zA-Z0-9]+$')]
    [string]$StartToken,
    [ValidateRange(1, 65535)]
    [int]$Port = 8601
)

$ErrorActionPreference = 'Stop'
try {
    . (Join-Path $PSScriptRoot 'windows-environment.ps1')
    Update-EnvironmentFromRegistry
    $npm = Get-Command 'npm.cmd' -CommandType Application -ErrorAction SilentlyContinue
    if ($null -eq $npm) {
        throw 'Windows npm is not available. Run jtScratch install first.'
    }

    # Hash the actual Windows build environment without exposing its values.
    if ($Action -eq 'build-info') {
        $node = Get-Command 'node.exe' -CommandType Application -ErrorAction SilentlyContinue
        if ($null -eq $node) {
            throw 'Windows Node.js is not available. Run jtScratch install first.'
        }
        Push-Location -LiteralPath $Directory
        try {
            $nodeVersion = & $node.Source '--version'
            if ($LASTEXITCODE -ne 0) { throw 'Could not determine the Windows Node.js version.' }
            $npmVersion = & $npm.Source '--version'
            if ($LASTEXITCODE -ne 0) { throw 'Could not determine the Windows npm version.' }
        }
        finally {
            Pop-Location
        }
        $environment = [Environment]::GetEnvironmentVariables()
        $values = @($node.Source, $nodeVersion, $npm.Source, $npmVersion)
        foreach ($name in @($environment.Keys | Sort-Object)) {
            $values += "$name=$($environment[$name])"
        }
        $bytes = [Text.Encoding]::UTF8.GetBytes(($values -join "`0"))
        $hasher = [Security.Cryptography.SHA256]::Create()
        try {
            [BitConverter]::ToString($hasher.ComputeHash($bytes)).Replace('-', '').ToLowerInvariant()
        }
        finally {
            $hasher.Dispose()
        }
        exit 0
    }

    # Serialize lifecycle scripts so concurrent native packages do not race on prebuild caches.
    $npmArgs = @(switch ($Action) {
        'install' { @('install', '--foreground-scripts') }
        'rebuild-dependencies' { @('rebuild', '--foreground-scripts') }
        'clean' { @('run', 'clean') }
        'fetch' { @('run', 'fetch') }
        'compile' { @('run', 'compile') }
        'workspace-build' {
            if (-not $Workspace) { throw 'A workspace is required for workspace-build.' }
            @('run', 'build', '--workspace', $Workspace)
        }
        'gui-clean' { @('run', 'clean', '--workspace', '@scratch/scratch-gui') }
        'gui-dist' { @('run', 'build:dist', '--workspace', '@scratch/scratch-gui') }
        'gui-register' { @('link', '--workspace', '@scratch/scratch-gui', '--no-save', '--foreground-scripts') }
        'gui-link' { @('link', '@scratch/scratch-gui', '--no-save', '--foreground-scripts') }
        'start' {
            if ($StartToken) { @('start', '--', "--jtScratch-start=$StartToken") }
            else { @('start') }
        }
        'workspace-start' {
            if (-not $Workspace) { throw 'A workspace is required for workspace-start.' }
            if ($StartToken) {
                @('run', 'start', '--workspace', $Workspace, '--', "--env=jtScratch-start=$StartToken")
            }
            else { @('run', 'start', '--workspace', $Workspace) }
        }
        's3h-start' { @('run', 'devserv') }
    })
    Push-Location -LiteralPath $Directory
    try {
        if ($Action -eq 'compile') {
            $env:NODE_ENV = 'production'
        }
        elseif ($Action -eq 'start' -or $Action -eq 'workspace-start' -or $Action -eq 's3h-start') {
            $env:NODE_ENV = 'development'
            if ($Action -ne 's3h-start') { $env:PORT = [string]$Port }
        }
        # Avoid replacing a global GUI package or link owned by another checkout.
        if ($Action -eq 'gui-register') {
            $globalRoot = & $npm.Source 'root' '-g'
            if ($LASTEXITCODE -ne 0 -or -not $globalRoot) {
                throw 'Could not locate the Windows npm global package directory.'
            }
            $globalGui = Join-Path $globalRoot '@scratch\scratch-gui'
            $existing = Get-Item -LiteralPath $globalGui -Force -ErrorAction SilentlyContinue
            if ($null -ne $existing) {
                $expected = (Resolve-Path -LiteralPath (Join-Path $Directory 'packages\scratch-gui')).ProviderPath
                if (-not $existing.LinkType -or -not $existing.Target -or
                    (Resolve-Path -LiteralPath $existing.Target[0]).ProviderPath -ne $expected) {
                    throw "Global npm package $globalGui already exists and does not point to $expected."
                }
            }
        }
        if ($Action -eq 'package') {
            & (Join-Path $Directory 'node_modules\.bin\electron-builder.cmd') --win nsis --x64 --publish never
        }
        elseif ($Action -eq 'package-dir') {
            & (Join-Path $Directory 'node_modules\.bin\electron-builder.cmd') --win --dir --x64 --publish never
        }
        elseif ($Action -eq 's3h-package') {
            & (Join-Path $Directory 'node_modules\.bin\electron-packager.cmd') $Directory jtS3H `
                --platform=win32 --arch=x64 --out $Directory --overwrite
        }
        elseif ($Action -eq 's3h-start') {
            & (Join-Path $PSScriptRoot 'windows-s3h-watch.ps1') -Directory $Directory
            $status = 0
        }
        else {
            & $npm.Source @npmArgs
        }
        if ($Action -ne 's3h-start') { $status = $LASTEXITCODE }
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
