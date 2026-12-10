# Run a selected npm command with the Windows Node.js environment.
param (
    [Parameter(Mandatory = $true)]
    [string]$Directory,
    [Parameter(Mandatory = $true)]
    [ValidateSet('install', 'install-without-optional', 'desktop-install', 'install-electron', 'rebuild-dependencies', 'clean', 'fetch', 'compile', 'package', 'package-dir',
        'start', 'workspace-start', 's3h-start', 'workspace-build', 'gui-clean', 'gui-dist',
        'gui-register', 'gui-unregister', 'gui-link', 'build-info')]
    [string]$Action,
    [ValidateSet('@scratch/task-herder', '@scratch/scratch-storage', '@scratch/scratch-svg-renderer',
        '@scratch/scratch-paint', '@scratch/scratch-render', '@scratch/scratch-vm', '@scratch/scratch-gui')]
    [string]$Workspace,
    [ValidatePattern('^jtScratch-start-[a-zA-Z0-9]+$')]
    [string]$StartToken,
    [ValidateRange(1, 65535)]
    [int]$Port = 8601,
    [string]$PreviousGui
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

# Return the resolved target of a link, or nothing when the path is missing or not a link.
function Resolve-LinkTarget {
    param ([Parameter(Mandatory = $true)][string]$Path)
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if ($null -eq $item -or -not $item.LinkType -or -not $item.Target) {
        return $null
    }
    $target = [string]@($item.Target)[0]
    if (-not [IO.Path]::IsPathRooted($target)) {
        $target = Join-Path (Split-Path -Parent $item.FullName) $target
    }
    $resolved = Resolve-Path -LiteralPath $target -ErrorAction SilentlyContinue
    if ($null -eq $resolved) {
        return $null
    }
    return $resolved.ProviderPath
}

# Remove a global GUI link whose target was deleted, and report whether it was removed.
function Remove-BrokenGuiLink {
    param ([Parameter(Mandatory = $true)][IO.FileSystemInfo]$Link)
    if (-not $Link.LinkType -or -not $Link.Target -or (Resolve-LinkTarget $Link.FullName)) {
        return $false
    }
    # Delete the link itself; there are no files behind it.
    $target = @($Link.Target)[0]
    $Link.Delete()
    Write-Host "Removed the broken global link to a missing GUI: $target"
    return $true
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
        # Desktop installs plainly unless the registered local GUI link can be kept (see below).
        'desktop-install' { @('install', '--foreground-scripts') }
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
            # The editor dev server can exceed the default heap (about 2 GB on an 8 GB machine)
            # when it recompiles after a change. Raise it unless the user set NODE_OPTIONS.
            if ($Action -eq 'workspace-start' -and [string]::IsNullOrEmpty($env:NODE_OPTIONS)) {
                $env:NODE_OPTIONS = '--max-old-space-size=4096'
                Write-Host 'Using a 4096 MB Node.js heap for the editor dev server (set NODE_OPTIONS to override).'
            }
        }
        # Keep Desktop's link to the local GUI when the global link points to the same GUI;
        # npm install would replace it with the registry GUI and fetch that GUI's dependencies.
        # The global link is per Node.js version with nvm-windows, so it may be missing.
        if ($Action -eq 'desktop-install') {
            $globalRoot = & $npm 'root' '-g'
            if ($LASTEXITCODE -ne 0 -or -not $globalRoot) {
                throw 'Could not locate the Windows npm global package directory.'
            }
            $desktopTarget = Resolve-LinkTarget (Join-Path $Directory 'node_modules\@scratch\scratch-gui')
            $globalTarget = Resolve-LinkTarget (Join-Path $globalRoot '@scratch\scratch-gui')
            if ($desktopTarget -and $desktopTarget -eq $globalTarget) {
                Write-Host "Keeping the Desktop link to the local GUI: $desktopTarget"
                $npmArgs = @('link', '@scratch/scratch-gui', '--no-save', '--foreground-scripts')
            }
        }
        # Avoid replacing a global GUI package or link owned by another checkout.
        if ($Action -eq 'gui-register') {
            $globalRoot = & $npm 'root' '-g'
            if ($LASTEXITCODE -ne 0 -or -not $globalRoot) {
                throw 'Could not locate the Windows npm global package directory.'
            }
            $globalGui = Join-Path $globalRoot '@scratch\scratch-gui'
            $existing = Get-Item -LiteralPath $globalGui -Force -ErrorAction SilentlyContinue
            if ($null -ne $existing -and -not (Remove-BrokenGuiLink $existing)) {
                $expected = (Resolve-Path -LiteralPath (Join-Path $Directory 'packages\scratch-gui')).ProviderPath
                if (-not $existing.LinkType -or -not $existing.Target -or
                    (Resolve-Path -LiteralPath $existing.Target[0]).ProviderPath -ne $expected) {
                    throw "Global npm package $globalGui already exists and does not point to $expected."
                }
            }
        }
        # Remove only a global link to the GUI of the previous repository location.
        # The previous location may no longer exist, so compare the recorded link targets.
        if ($Action -eq 'gui-unregister') {
            if (-not $PreviousGui) { throw 'A previous GUI path is required for gui-unregister.' }
            $globalRoot = & $npm 'root' '-g'
            if ($LASTEXITCODE -ne 0 -or -not $globalRoot) {
                throw 'Could not locate the Windows npm global package directory.'
            }
            $globalGui = Join-Path $globalRoot '@scratch\scratch-gui'
            $existing = Get-Item -LiteralPath $globalGui -Force -ErrorAction SilentlyContinue
            if ($null -ne $existing) {
                $target = $null
                if ($existing.LinkType -and $existing.Target) {
                    $target = ([string]@($existing.Target)[0]).TrimEnd('\')
                }
                if ($target -eq $PreviousGui.TrimEnd('\')) {
                    # Delete the link itself, never the files behind it.
                    $existing.Delete()
                    Write-Host "Removed the global link to the previous GUI: $PreviousGui"
                }
                elseif ($target -ne (Join-Path $Directory 'packages\scratch-gui') -and
                    -not (Remove-BrokenGuiLink $existing)) {
                    throw "Global npm package $globalGui already exists and does not point to $PreviousGui. Remove it and retry."
                }
            }
            $status = 0
        }
        elseif ($Action -eq 'install-electron') {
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
        if ($Action -ne 's3h-start' -and $Action -ne 'install-electron' -and $Action -ne 'gui-unregister') { $status = $LASTEXITCODE }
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
