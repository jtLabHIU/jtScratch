# Stop only a verified process and the descendants captured under it.
function Stop-OwnedProcessTree {
    param([int]$RootId, [datetime]$Created)

    $snapshot = @(Get-CimInstance Win32_Process)
    $root = $snapshot | Where-Object { $_.ProcessId -eq $RootId } | Select-Object -First 1
    if ($null -eq $root) { return }
    if ($root.CreationDate -ne $Created) { throw "Process $RootId changed before it could be stopped." }
    $pending = [System.Collections.Generic.Queue[object]]::new()
    $ordered = [System.Collections.Generic.List[object]]::new()
    $visited = [System.Collections.Generic.HashSet[int]]::new()
    $pending.Enqueue($root)
    while ($pending.Count -gt 0) {
        $process = $pending.Dequeue()
        if (-not $visited.Add([int]$process.ProcessId)) { continue }
        if ($process.Name -in @('chrome.exe', 'msedge.exe', 'firefox.exe')) { continue }
        $ordered.Add($process)
        foreach ($child in $snapshot) {
            if ($child.ParentProcessId -eq $process.ProcessId -and $child.CreationDate -ge $process.CreationDate) {
                $pending.Enqueue($child)
            }
        }
    }
    # Stop parents before their children. Stopping children first makes Electron report
    # crashed helper processes and start new ones that are not in the captured list.
    # Children that exit with their parent are skipped below; if such a process ID has
    # already been reused by another process, the captured process is gone and is skipped too.
    foreach ($expected in $ordered) {
        $current = Get-CimInstance Win32_Process -Filter "ProcessId = $($expected.ProcessId)"
        if ($null -eq $current) { continue }
        if ($current.CreationDate -ne $expected.CreationDate -or $current.Name -ne $expected.Name) {
            continue
        }
        try {
            kill $current.ProcessId -ErrorAction Stop
        }
        catch [Microsoft.PowerShell.Commands.ProcessCommandException] {
            $remaining = Get-CimInstance Win32_Process -Filter "ProcessId = $($expected.ProcessId)"
            if ($null -ne $remaining -and $remaining.CreationDate -eq $expected.CreationDate) { throw }
        }
    }
}
