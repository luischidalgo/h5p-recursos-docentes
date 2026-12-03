# Verify the interpreter and its dependencies before invoking Python.
$ErrorActionPreference = 'Stop'
function Read-RegularItem([string]$Path, [bool]$Directory) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -ne $Directory -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'UNSAFE_RUNTIME_PATH'
    }
    return $item
}
function Assert-Hash([string]$Path, [string]$Expected) {
    $null = Read-RegularItem $Path $false
    if ($Expected -notmatch '^[a-fA-F0-9]{64}$' -or (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ine $Expected) {
        throw 'HASH_MISMATCH'
    }
}
try {
    $plugin = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
    $parent = [IO.DirectoryInfo]$PSScriptRoot
    while ($parent) {
        $null = Read-RegularItem $parent.FullName $true
        $parent = $parent.Parent
    }
    $runtime = Join-Path $plugin 'runtime'
    $null = Read-RegularItem $runtime $true
    $manifestPath = Join-Path $runtime 'RUNTIME_MANIFEST.json'
    $adapter = Join-Path $PSScriptRoot 'adapter.py'
    Assert-Hash $manifestPath 'd8c039cc12d83c4a78367b21f606462a5cb2e2ae9728e7bf558d97e6f9a134e4'
    Assert-Hash $adapter '30D78BF2C23211D9775F9FF653D40CEA0B15A766371C6405B30823D1344665FD'
    $inventory = (Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json).files
    $pythonDir = Join-Path $runtime 'python'
    $null = Read-RegularItem $pythonDir $true
    $expected = @($inventory.PSObject.Properties | Where-Object Name -like 'python/*')
    $actual = @(Get-ChildItem -LiteralPath $pythonDir -Force)
    if ($expected.Count -ne $actual.Count) { throw 'PYTHON_INVENTORY_MISMATCH' }
    foreach ($entry in $expected) {
        if ($entry.Name -notmatch '^python/[a-zA-Z0-9_.-]+$') { throw 'UNSAFE_RUNTIME_PATH' }
        Assert-Hash (Join-Path $runtime $entry.Name) $entry.Value
    }
    if ($null -eq $inventory.'python/python.exe') { throw 'PORTABLE_RUNTIME_MISSING' }
} catch {
    @{status='BLOCKED'; code='BOOTSTRAP_INTEGRITY_FAILED'} | ConvertTo-Json -Compress
    exit 3
}
& (Join-Path $pythonDir 'python.exe') -I -B $adapter @args
exit $LASTEXITCODE


