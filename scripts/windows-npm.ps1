# Run a selected npm command with the Windows Node.js environment.
param (
    [Parameter(Mandatory = $true)]
    [string]$Directory,
    [Parameter(Mandatory = $true)]
    [ValidateSet('install', 'install-without-optional', 'install-electron', 'rebuild-dependencies', 'clean', 'fetch', 'compile', 'package', 'package-dir',
        'start', 'workspace-start', 's3h-start', 'workspace-build', 'gui-clean', 'gui-dist',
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

# Prefer the command bundled with the nvm-activated Node.js in NVM_SYMLINK so a stray
# globally installed copy elsewhere on PATH cannot shadow it, then fall back to the
# first PATH match the shell would run.
function Find-WindowsNodeCommand {
    param ([Parameter(Mandatory = $true)][string]$Name)
    if (-not [string]::IsNullOrWhiteSpace($env:NVM_SYMLINK)) {
        $candidate = Join-Path $env:NVM_SYMLINK $Name
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            return $candidate
        }
    }
    $command = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($null -ne $command) {
        return $command.Source
    }
    return $null
}

try {
    . (Join-Path $PSScriptRoot 'windows-environment.ps1')
    Update-EnvironmentFromRegistry
    $npm = Find-WindowsNodeCommand 'npm.cmd'
    if ($null -eq $npm) {
        throw 'Windows npm is not available. Run jtScratch install first.'
    }

    # Hash the actual Windows build environment without exposing its values.
    if ($Action -eq 'build-info') {
        $node = Find-WindowsNodeCommand 'node.exe'
        if ($null -eq $node) {
            throw 'Windows Node.js is not available. Run jtScratch install first.'
        }
        Push-Location -LiteralPath $Directory
        try {
            $nodeVersion = & $node '--version'
            if ($LASTEXITCODE -ne 0) { throw 'Could not determine the Windows Node.js version.' }
            $npmVersion = & $npm '--version'
            if ($LASTEXITCODE -ne 0) { throw 'Could not determine the Windows npm version.' }
        }
        finally {
            Pop-Location
        }
        $environment = [Environment]::GetEnvironmentVariables()
        $values = @($node, $nodeVersion, $npm, $npmVersion)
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
        # s3h never uses noble's optional HCI binding; npm can only omit all optional dependencies.
        'install-without-optional' { @('install', '--foreground-scripts', '--omit=optional') }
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
            $globalRoot = & $npm 'root' '-g'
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
        if ($Action -eq 'install-electron') {
            $node = Find-WindowsNodeCommand 'node.exe'
            if ($null -eq $node) {
                throw 'Windows Node.js is not available. Run jtScratch install first.'
            }
            $installer = Join-Path $Directory 'node_modules\electron\install.js'
            if (-not (Test-Path -LiteralPath $installer -PathType Leaf)) {
                throw "Electron installer not found: $installer"
            }
            & $node $installer
            if ($LASTEXITCODE -ne 0) {
                throw "Electron installation failed (exit code $LASTEXITCODE)."
            }
            $electron = Join-Path $Directory 'node_modules\electron\dist\electron.exe'
            if (-not (Test-Path -LiteralPath $electron -PathType Leaf)) {
                throw "Electron installation did not produce $electron."
            }
            $status = 0
        }
        elseif ($Action -eq 'package') {
            & (Join-Path $Directory 'node_modules\.bin\electron-builder.cmd') --win nsis --x64 --publish never
        }
        elseif ($Action -eq 'package-dir') {
            & (Join-Path $Directory 'node_modules\.bin\electron-builder.cmd') --win --dir --x64 --publish never
        }
        elseif ($Action -eq 's3h-start') {
            $watchArgs = @{ Directory = $Directory }
            if ($StartToken) { $watchArgs.StartToken = $StartToken }
            & (Join-Path $PSScriptRoot 'windows-s3h-watch.ps1') @watchArgs
            $status = 0
        }
        else {
            & $npm @npmArgs
        }
        if ($Action -ne 's3h-start' -and $Action -ne 'install-electron') { $status = $LASTEXITCODE }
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
