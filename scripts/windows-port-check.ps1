# Check that a Windows TCP port can be bound without stopping its owner.
param([Parameter(Mandatory = $true)][int]$Port)
$ErrorActionPreference = 'Stop'
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Any, $Port)
try {
    $listener.Start()
}
catch {
    [Console]::Error.WriteLine("Error: Windows TCP port $Port is unavailable: $($_.Exception.Message)")
    exit 1
}
finally {
    $listener.Stop()
}
