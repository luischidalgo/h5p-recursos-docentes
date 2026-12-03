[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Design,
    [Parameter(Mandatory)][string]$DesignSha256,
    [string]$Assets,
    [string]$AssetsSha256,
    [Parameter(Mandatory)][string]$Output
)
$ErrorActionPreference = 'Stop'
$runtimeRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $runtimeRoot 'python\python.exe'
$builder = Join-Path $runtimeRoot 'app\build_v043.py'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'PORTABLE_PYTHON_MISSING' }
if (-not (Test-Path -LiteralPath $builder -PathType Leaf)) { throw 'BUILDER_MISSING' }
$outPath = [IO.Path]::GetFullPath($Output)
if (Test-Path -LiteralPath $outPath) { throw 'OUTPUT_MUST_BE_NEW' }
$parent = Split-Path -Parent $outPath
if (-not (Test-Path -LiteralPath $parent -PathType Container)) { New-Item -ItemType Directory -Path $parent | Out-Null }
if ((Get-Item -LiteralPath $parent).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'OUTPUT_PARENT_REPARSE_POINT_BLOCKED' }
New-Item -ItemType Directory -Path $outPath | Out-Null
$args = @('-I', '-B', $builder, '--design', [IO.Path]::GetFullPath($Design), '--design-sha256', $DesignSha256.ToLowerInvariant(), '--output', (Join-Path $outPath 'candidate.h5p'))
if (($Assets -and -not $AssetsSha256) -or (-not $Assets -and $AssetsSha256)) { throw 'ASSET_PATH_HASH_PAIR_REQUIRED' }
if ($Assets) { $args += @('--assets', [IO.Path]::GetFullPath($Assets), '--assets-sha256', $AssetsSha256.ToLowerInvariant()) }
& $python @args
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if (-not (Test-Path -LiteralPath (Join-Path $outPath 'SUITE_EXECUTION_RESULT.json') -PathType Leaf)) { throw 'BUILD_RESULT_MISSING' }
Write-Output ('OUTPUT=' + $outPath)
