# Stop only processes belonging to this launcher.
param (
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^jtScratch-start-[a-zA-Z0-9]+$')]
    [string]$StartToken
)

$ErrorActionPreference = 'Stop'
try {
    . (Join-Path $PSScriptRoot 'windows-process-tree.ps1')
    $processes = @(Get-CimInstance Win32_Process)
    $roots = [System.Collections.Generic.List[object]]::new()
    foreach ($process in $processes) {
        if ($process.CommandLine -and (
            (($process.Name -eq 'node.exe' -or $process.Name -eq 'cmd.exe') -and
                ($process.CommandLine.Contains("--jtScratch-start=$StartToken") -or
                 $process.CommandLine.Contains("--env=jtScratch-start=$StartToken"))) -or
            # s3h Electron carries the token because Ctrl+C can end its watcher first.
            ($process.Name -eq 'electron.exe' -and
                $process.CommandLine.Contains("--jtScratch-start=$StartToken")) -or
            ($process.Name -eq 'powershell.exe' -and
                $process.CommandLine.Contains('windows-npm.ps1') -and
                $process.CommandLine.Contains("-StartToken $StartToken")))) {
            $roots.Add($process)
        }
    }
    if ($roots.Count -eq 0) {
        throw "No Windows start process found for $StartToken; verify whether it is still running."
    }
    foreach ($root in $roots) {
        Stop-OwnedProcessTree -RootId $root.ProcessId -Created $root.CreationDate
    }
    Write-Output 'jtScratch development processes stopped.'
}
catch {
    [Console]::Error.WriteLine("Error stopping Windows start: $($_.Exception.Message)")
    exit 1
}
