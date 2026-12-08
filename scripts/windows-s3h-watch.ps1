# Run s3h directly and restart only its process tree when source files change.
param(
    [Parameter(Mandatory = $true)][string]$Directory,
    # Marks Electron so that windows-stop.ps1 can find it even after this watcher has exited.
    [ValidatePattern('^jtScratch-start-[a-zA-Z0-9]+$')]
    [string]$StartToken
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'windows-process-tree.ps1')
$electron = Join-Path $Directory 'node_modules\electron\dist\electron.exe'
if (-not (Test-Path -LiteralPath $electron -PathType Leaf)) {
    throw 'Windows s3h Electron is missing. See the s3h installation instructions.'
}
$env:JTS3H_MODE_DEVSERV = 'true'
$watcher = [System.IO.FileSystemWatcher]::new($Directory)
$watcher.IncludeSubdirectories = $true
$watcher.NotifyFilter = [IO.NotifyFilters]'FileName, DirectoryName, LastWrite'
$watcher.InternalBufferSize = 32768
$prefix = "jtScratch-s3h-$PID"
$process = $null
$root = $null

function Start-S3H {
    $arguments = @('.')
    if ($StartToken) { $arguments += "--jtScratch-start=$StartToken" }
    $script:process = Start-Process -FilePath $electron -ArgumentList $arguments -WorkingDirectory $Directory `
        -NoNewWindow -PassThru
    $null = $script:process.Handle
    $script:root = Get-CimInstance Win32_Process -Filter "ProcessId = $($script:process.Id)"
    if ($null -eq $script:root) {
        $script:process.Refresh()
        if (-not $script:process.HasExited) {
            throw "Could not identify s3h process $($script:process.Id) for safe cleanup; it may still be running."
        }
    }
}

function Stop-S3H {
    if ($null -ne $script:root) {
        Stop-OwnedProcessTree -RootId $script:root.ProcessId -Created $script:root.CreationDate
    }
    $script:root = $null
    $script:process = $null
}

function Test-SourceEvent($event) {
    if ($event.SourceIdentifier -eq "$prefix-error") {
        throw "s3h source monitoring failed: $($event.SourceEventArgs.GetException().Message)"
    }
    $paths = @($event.SourceEventArgs.FullPath)
    if ($event.SourceEventArgs -is [System.IO.RenamedEventArgs]) {
        $paths += $event.SourceEventArgs.OldFullPath
    }
    foreach ($path in $paths) {
        $relative = $path.Substring($Directory.TrimEnd([char[]]'\/').Length).TrimStart([char[]]'\/')
        if ($relative -match '^(src|asset)([\\/]|$)' -or $relative -eq 'package.json') {
            return $true
        }
    }
    return $false
}

try {
    foreach ($eventName in @('Changed', 'Created', 'Deleted', 'Renamed', 'Error')) {
        Register-ObjectEvent -InputObject $watcher -EventName $eventName `
            -SourceIdentifier "$prefix-$($eventName.ToLowerInvariant())" | Out-Null
    }
    $watcher.EnableRaisingEvents = $true
    Start-S3H
    while ($true) {
        $event = Wait-Event -Timeout 1
        $restart = $false
        if ($null -ne $event) {
            $restart = Test-SourceEvent $event
            Remove-Event -EventIdentifier $event.EventIdentifier
            Start-Sleep -Milliseconds 500
            foreach ($queued in @(Get-Event | Where-Object { $_.SourceIdentifier -like "$prefix-*" })) {
                if (Test-SourceEvent $queued) { $restart = $true }
                Remove-Event -EventIdentifier $queued.EventIdentifier
            }
        }
        if ($null -ne $process) {
            $process.Refresh()
            if ($process.HasExited) {
                $process.WaitForExit()
                $exitCode = $process.ExitCode
                if ($null -eq $exitCode) {
                    throw 'Could not determine why s3h exited.'
                }
                if ($exitCode -eq 0) {
                    Write-Output 's3h exited normally; stopping source monitoring.'
                    return
                }
                Write-Warning "s3h exited with code $exitCode; change a source file to retry."
                $process = $null
            }
        }
        if ($restart) {
            Write-Output 's3h source changed; restarting s3h.'
            Stop-S3H
            Start-S3H
        }
    }
}
finally {
    $watcher.EnableRaisingEvents = $false
    Get-EventSubscriber | Where-Object { $_.SourceIdentifier -like "$prefix-*" } | Unregister-Event
    $watcher.Dispose()
    Stop-S3H
}
