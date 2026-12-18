param([ValidateSet('Win32','x64')][string]$Platform)
$ErrorActionPreference = 'Stop'
if ([Environment]::Is64BitProcess -ne ($Platform -eq 'x64')) { throw 'Wrong test process architecture' }
$file = (Resolve-Path "$PSScriptRoot\dist\$Platform\TsReader.ax").Path
$reg = "$env:windir\System32\regsvr32.exe"
$clsid = [guid]'b9559486-e1bb-45d3-a2a2-9a7afe49b23f'
if (Test-Path "Registry::HKEY_CLASSES_ROOT\CLSID\{$clsid}") { throw 'Existing TsReader registration found' }
if ((Start-Process $reg -ArgumentList "/s ""$file""" -Wait -PassThru).ExitCode) { throw 'Registration failed' }
try {
    $filter = [Activator]::CreateInstance([type]::GetTypeFromCLSID($clsid, $true))
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($filter)
    Get-FileHash $file
} finally {
    if ((Start-Process $reg -ArgumentList "/u /s ""$file""" -Wait -PassThru).ExitCode) { throw 'Unregistration failed' }
}
