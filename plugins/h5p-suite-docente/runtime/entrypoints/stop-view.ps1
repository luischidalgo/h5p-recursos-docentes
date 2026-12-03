[CmdletBinding()]
param([string]$StateDir)
$ErrorActionPreference = 'Stop'
$systemModules = Join-Path $PSHOME 'Modules'
Import-Module (Join-Path $systemModules 'Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1') -Force -ErrorAction Stop
Import-Module (Join-Path $systemModules 'Microsoft.PowerShell.Management\Microsoft.PowerShell.Management.psd1') -Force -ErrorAction Stop
Import-Module (Join-Path $systemModules 'CimCmdlets\CimCmdlets.psd1') -Force -ErrorAction Stop
if (-not $StateDir) { $StateDir = Join-Path $env:LOCALAPPDATA 'H5P_Copilot_Docente\viewer' }
$statePath = [IO.Path]::GetFullPath($StateDir)
$active = Join-Path $statePath 'active.json'
if (-not (Test-Path -LiteralPath $active -PathType Leaf)) { Write-Output 'VIEWER=NOT_RUNNING'; exit 0 }
$info = Get-Content -Raw -LiteralPath $active | ConvertFrom-Json
$runtimeRoot = Split-Path -Parent $PSScriptRoot
$expectedPython = [IO.Path]::GetFullPath((Join-Path $runtimeRoot 'python\python.exe'))
$expectedServer = [IO.Path]::GetFullPath((Join-Path $runtimeRoot 'app\player_server.py'))
$proc = Get-CimInstance Win32_Process -Filter ("ProcessId = " + [int]$info.pid) -ErrorAction SilentlyContinue
if (-not $proc) { Remove-Item -LiteralPath $active -Force; Write-Output 'VIEWER=STALE_STATE_CLEARED'; exit 0 }
if (-not $proc.ExecutablePath -or [IO.Path]::GetFullPath($proc.ExecutablePath) -ine $expectedPython -or -not $proc.CommandLine.Contains($expectedServer) -or -not $proc.CommandLine.Contains($statePath)) {
    throw 'VIEWER_PROCESS_IDENTITY_MISMATCH'
}
Stop-Process -Id ([int]$info.pid) -Force
$deadline = (Get-Date).AddSeconds(5)
while ((Get-Date) -lt $deadline -and (Get-Process -Id ([int]$info.pid) -ErrorAction SilentlyContinue)) { Start-Sleep -Milliseconds 150 }
if (Get-Process -Id ([int]$info.pid) -ErrorAction SilentlyContinue) { throw 'VIEWER_STOP_TIMEOUT' }
Remove-Item -LiteralPath $active -Force
Write-Output 'VIEWER=STOPPED_VERIFIED_PROCESS'
