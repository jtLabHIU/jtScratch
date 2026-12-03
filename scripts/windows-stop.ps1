# Stop this launcher's process tree without closing Electron windows.
param (
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^jtScratch-start-[a-zA-Z0-9]+$')]
    [string]$StartToken
)

$ErrorActionPreference = 'Stop'
try {
    $processes = @(Get-CimInstance Win32_Process)
    $pending = [System.Collections.Generic.Queue[object]]::new()
    foreach ($process in $processes) {
        if ($process.CommandLine -and (
            (($process.Name -eq 'node.exe' -or $process.Name -eq 'cmd.exe') -and
                $process.CommandLine.Contains("--jtScratch-start=$StartToken")) -or
            ($process.Name -eq 'powershell.exe' -and
                $process.CommandLine.Contains('windows-npm.ps1') -and
                $process.CommandLine.Contains("-StartToken $StartToken")))) {
            $pending.Enqueue($process)
        }
    }
    if ($pending.Count -eq 0) {
        throw "No Windows start process found for $StartToken; verify whether it is still running."
    }
    $toStop = [System.Collections.Generic.List[object]]::new()
    $visited = [System.Collections.Generic.HashSet[int]]::new()
    while ($pending.Count -gt 0) {
        $current = $pending.Dequeue()
        if (-not $visited.Add([int]$current.ProcessId)) {
            continue
        }
        if ($current.Name -eq 'electron.exe') {
            continue
        }
        $toStop.Add($current)
        foreach ($child in $processes) {
            if ($child.ParentProcessId -eq $current.ProcessId) {
                $pending.Enqueue($child)
            }
        }
    }

    for ($i = $toStop.Count - 1; $i -ge 0; $i--) {
        $expected = $toStop[$i]
        $current = Get-CimInstance Win32_Process -Filter "ProcessId = $($expected.ProcessId)"
        if ($null -eq $current) {
            continue
        }
        if ($current.CreationDate -ne $expected.CreationDate -or $current.Name -ne $expected.Name) {
            throw "Windows process $($expected.ProcessId) changed before it could be stopped."
        }
        try {
            kill $current.ProcessId -ErrorAction Stop
        }
        catch [Microsoft.PowerShell.Commands.ProcessCommandException] {
            $remaining = Get-CimInstance Win32_Process -Filter "ProcessId = $($expected.ProcessId)"
            if ($null -ne $remaining -and $remaining.CreationDate -eq $expected.CreationDate) {
                throw
            }
        }
    }
    Write-Output 'Scratch development server stopped. If the Scratch window remains open, close it manually.'
}
catch {
    [Console]::Error.WriteLine("Error stopping Windows start: $($_.Exception.Message)")
    exit 1
}
