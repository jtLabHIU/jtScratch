# Check both IP families and stop confirmed port owners when requested.
param(
    [Parameter(Mandatory = $true)][int]$Port,
    [switch]$AllowStop
)
$ErrorActionPreference = 'Stop'

function Test-PortAvailable {
    $socket = $null
    try {
        $socket = [System.Net.Sockets.Socket]::new(
            [System.Net.Sockets.AddressFamily]::InterNetworkV6,
            [System.Net.Sockets.SocketType]::Stream,
            [System.Net.Sockets.ProtocolType]::Tcp
        )
        $socket.DualMode = $true
        $socket.ExclusiveAddressUse = $true
        $socket.Bind([System.Net.IPEndPoint]::new([System.Net.IPAddress]::IPv6Any, $Port))
        return $true
    }
    catch [System.Net.Sockets.SocketException] {
        if ($_.Exception.SocketErrorCode -eq [System.Net.Sockets.SocketError]::AddressAlreadyInUse -or
            $_.Exception.SocketErrorCode -eq [System.Net.Sockets.SocketError]::AccessDenied) {
            return $false
        }
        throw
    }
    finally {
        if ($null -ne $socket) { $socket.Dispose() }
    }
}

function Get-PortOwners {
    $ids = @(Get-NetTCPConnection -State Listen -ErrorAction Stop |
        Where-Object { $_.LocalPort -eq $Port } |
        Select-Object -ExpandProperty OwningProcess -Unique)
    foreach ($id in $ids) {
        $process = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
        if ($null -eq $process -or $id -le 4) {
            throw "Cannot safely identify or stop port $Port owner PID $id."
        }
        $process
    }
}

try {
    if (Test-PortAvailable) { exit 0 }
    $owners = @(Get-PortOwners)
    if ($owners.Count -eq 0) {
        throw "Port $Port is unavailable, but no listening process was found."
    }
    foreach ($owner in $owners) {
        Write-Output "Port $Port is used by $($owner.Name) (PID $($owner.ProcessId))."
    }
    if (-not $AllowStop) {
        throw 'Interactive confirmation is required to stop these processes.'
    }
    $answer = Read-Host 'Stop the listed processes and continue? Unsaved work may be lost. [y/N]'
    if ($answer -notin @('y', 'yes')) {
        throw 'Port owners were not stopped.'
    }
    $currentOwners = @(Get-PortOwners)
    if ($currentOwners.Count -ne $owners.Count) {
        throw "Port $Port owners changed; no processes were stopped."
    }
    foreach ($owner in $owners) {
        $current = @($currentOwners | Where-Object { $_.ProcessId -eq $owner.ProcessId })
        if ($current.Count -ne 1 -or $current[0].CreationDate -ne $owner.CreationDate -or
            $current[0].Name -ne $owner.Name) {
            throw "Port $Port owners changed; no processes were stopped."
        }
    }
    foreach ($owner in $owners) {
        $current = Get-CimInstance Win32_Process -Filter "ProcessId = $($owner.ProcessId)"
        if ($null -eq $current -or $current.CreationDate -ne $owner.CreationDate) {
            throw "Port owner PID $($owner.ProcessId) changed before it could be stopped."
        }
        $listening = @(Get-NetTCPConnection -State Listen -ErrorAction Stop |
            Where-Object { $_.LocalPort -eq $Port -and $_.OwningProcess -eq $owner.ProcessId })
        if ($listening.Count -eq 0) {
            throw "PID $($owner.ProcessId) no longer listens on port $Port."
        }
        Stop-Process -Id $owner.ProcessId -ErrorAction Stop
        Write-Output "Stopped $($owner.Name) (PID $($owner.ProcessId))."
    }
    for ($i = 0; $i -lt 50; $i++) {
        if (Test-PortAvailable) { exit 0 }
        Start-Sleep -Milliseconds 200
    }
    throw "Port $Port is still unavailable after stopping its owners."
}
catch {
    [Console]::Error.WriteLine("Error: $($_.Exception.Message)")
    exit 1
}
