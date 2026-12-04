# Open the editor in an external browser after this launcher's server starts listening.
param (
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^jtScratch-start-[a-zA-Z0-9]+$')]
    [string]$StartToken,
    [int]$Port = 8601
)
$ErrorActionPreference = 'Stop'
try {
    $root = $null
    for ($i = 0; $i -lt 10 -and $null -eq $root; $i++) {
        $root = Get-CimInstance Win32_Process | Where-Object {
            $_.Name -eq 'powershell.exe' -and $_.CommandLine -and
            $_.CommandLine.Contains('windows-npm.ps1') -and
            $_.CommandLine.Contains("-StartToken $StartToken")
        } | Select-Object -First 1
        if ($null -eq $root) { Start-Sleep -Seconds 1 }
    }
    if ($null -eq $root) { throw 'Editor launcher was not found; browser was not opened.' }
    while ($true) {
        $processes = @(Get-CimInstance Win32_Process)
        $currentRoot = $processes | Where-Object { $_.ProcessId -eq $root.ProcessId } | Select-Object -First 1
        if ($null -eq $currentRoot -or $currentRoot.CreationDate -ne $root.CreationDate) {
            throw 'Editor launcher exited before its server was ready.'
        }
        $listeners = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
        foreach ($listener in $listeners) {
            $current = $processes | Where-Object { $_.ProcessId -eq $listener.OwningProcess } | Select-Object -First 1
            while ($null -ne $current -and $current.ProcessId -ne $root.ProcessId) {
                $parentId = $current.ParentProcessId
                $current = $processes | Where-Object { $_.ProcessId -eq $parentId } | Select-Object -First 1
            }
            if ($null -eq $current) { continue }
            $url = "http://localhost:$Port/"
            $browser = Get-ItemPropertyValue -Path `
                'HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice' `
                -Name ProgId -ErrorAction Stop
            $key = [Microsoft.Win32.Registry]::ClassesRoot.OpenSubKey("$browser\shell\open\command")
            try {
                $command = if ($null -ne $key) { $key.GetValue([string]::Empty) } else { '' }
            }
            finally {
                if ($null -ne $key) { $key.Close() }
            }
            if ($browser -eq 'ChromeHTML' -and $command -match '^"([^"]+\\chrome\.exe)"' -and
                (Test-Path -LiteralPath $Matches[1] -PathType Leaf)) {
                Start-Process -FilePath $Matches[1] -ArgumentList '--new-window', $url
            }
            else {
                Start-Process -FilePath $url
            }
            Write-Output "Opened the editor in an external browser: $url"
            exit 0
        }
        Start-Sleep -Seconds 1
    }
}
catch {
    [Console]::Error.WriteLine("Error: Could not open the editor browser: $($_.Exception.Message)")
    exit 1
}
