[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$H5P,
    [Parameter(Mandatory)][string]$Sha256,
    [string]$StateDir
)
$ErrorActionPreference = 'Stop'
# Codex may prepend a reduced PowerShell module directory to PSModulePath.
# Import the OS-bundled modules explicitly so the supported child host has the
# same cmdlets regardless of the caller's profile or module search order.
$systemModules = Join-Path $PSHOME 'Modules'
Import-Module (Join-Path $systemModules 'Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1') -Force -ErrorAction Stop
Import-Module (Join-Path $systemModules 'Microsoft.PowerShell.Management\Microsoft.PowerShell.Management.psd1') -Force -ErrorAction Stop
$runtimeRoot = Split-Path -Parent $PSScriptRoot
$pluginRoot = Split-Path -Parent $runtimeRoot
$python = Join-Path $runtimeRoot 'python\python.exe'
$server = Join-Path $runtimeRoot 'app\player_server.py'
if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or -not (Test-Path -LiteralPath $server -PathType Leaf)) { throw 'LOCAL_PLAYER_RUNTIME_MISSING' }
$h5pPath = [IO.Path]::GetFullPath($H5P)
if (-not (Test-Path -LiteralPath $h5pPath -PathType Leaf)) { throw 'H5P_FILE_MISSING' }
if ((Get-FileHash -LiteralPath $h5pPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Sha256.ToLowerInvariant()) { throw 'CANDIDATE_HASH_MISMATCH' }
if (-not $StateDir) { $StateDir = Join-Path $env:LOCALAPPDATA 'H5P_Copilot_Docente\viewer' }
$statePath = [IO.Path]::GetFullPath($StateDir)
if (-not (Test-Path -LiteralPath $statePath)) { New-Item -ItemType Directory -Force -Path $statePath | Out-Null }
if ((Get-Item -LiteralPath $statePath).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'VIEW_STATE_REPARSE_POINT_BLOCKED' }
$active = Join-Path $statePath 'active.json'
if (Test-Path -LiteralPath $active -PathType Leaf) {
    try {
        $old = Get-Content -Raw -LiteralPath $active | ConvertFrom-Json
        $proc = Get-CimInstance Win32_Process -Filter ("ProcessId = " + [int]$old.pid) -ErrorAction SilentlyContinue
        if ($proc -and $proc.ExecutablePath -and ([IO.Path]::GetFullPath($proc.ExecutablePath) -ieq [IO.Path]::GetFullPath($python)) -and $proc.CommandLine.Contains($server)) {
            $health = Invoke-RestMethod -Uri ($old.url -replace '/player$','/api/health') -TimeoutSec 3
            if ($health.candidate_sha256 -eq $Sha256.ToLowerInvariant()) {
                Write-Output ('URL=' + $old.url)
                Write-Output ('CANDIDATE_SHA256=' + $Sha256.ToLowerInvariant())
                Write-Output 'SERVER=REUSED_VERIFIED'
                exit 0
            }
            throw 'A different H5P viewer is already active in this state directory.'
        }
    } catch {
        if ($_.Exception.Message -like '*different H5P viewer*') { throw }
    }
}
$stdout = Join-Path $statePath 'viewer.stdout.log'
$stderr = Join-Path $statePath 'viewer.stderr.log'
$argList = @('-I', '-B', ('"' + $server + '"'), '--candidate', ('"' + $h5pPath + '"'), '--sha256', $Sha256.ToLowerInvariant(), '--state-dir', ('"' + $statePath + '"'), '--port', '0')
$proc = Start-Process -FilePath $python -ArgumentList $argList -PassThru -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr
$deadline = (Get-Date).AddSeconds(15)
while ((Get-Date) -lt $deadline) {
    if ($proc.HasExited) {
        $detail = if (Test-Path $stderr) { Get-Content -Raw $stderr } else { 'no stderr' }
        throw ('LOCAL_PLAYER_START_FAILED: ' + $detail)
    }
    if (Test-Path -LiteralPath $active -PathType Leaf) {
        try {
            $info = Get-Content -Raw -LiteralPath $active | ConvertFrom-Json
            if ($info.status -eq 'ACTIVE' -and $info.candidate_sha256 -eq $Sha256.ToLowerInvariant() -and $info.pid -eq $proc.Id) {
                $health = Invoke-RestMethod -Uri ($info.url -replace '/player$','/api/health') -TimeoutSec 3
                if ($health.status -eq 'LOCAL_PLAYER_SERVER_READY' -and $health.candidate_sha256 -eq $Sha256.ToLowerInvariant()) {
                    Write-Output ('URL=' + $info.url)
                    Write-Output ('CANDIDATE_SHA256=' + $Sha256.ToLowerInvariant())
                    Write-Output 'SERVER=STARTED_AND_HEALTH_CHECKED'
                    exit 0
                }
            }
        } catch { }
    }
    Start-Sleep -Milliseconds 250
}
try { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue } catch {}
throw 'LOCAL_PLAYER_READY_TIMEOUT'
