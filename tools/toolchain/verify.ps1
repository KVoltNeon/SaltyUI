[CmdletBinding()]
param(
    [string]$Blood
)

$ErrorActionPreference = 'Stop'
if (!$Blood) { $Blood = Join-Path $PSScriptRoot '..\..\..\SaltyUI-references\blood-0.0.30\bin\blood.exe' }
$compiler = Get-Command $Blood -CommandType Application -ErrorAction Stop |
    Select-Object -First 1 -ExpandProperty Source
$version = & $compiler --version
if ($LASTEXITCODE -or $version -notmatch '^blood 0\.0\.30\b') { throw "Expected Blood 0.0.30, got $version" }
Write-Host $version
$source = Join-Path $PSScriptRoot '..\..\tests\toolchain'
$tmp = (Get-Item -LiteralPath ([IO.Path]::GetTempPath())).FullName.TrimEnd('\')
$probe = (New-Item -ItemType Directory -Path (Join-Path $tmp ('salty-abi-' + [guid]::NewGuid()))).FullName
$previousDb = $env:BLOOD_DB
$previousCacheLimit = $env:BLOOD_CACHE_MAX_GB
Push-Location -LiteralPath $probe
try {
    $env:BLOOD_DB = $null
    if ($previousCacheLimit -ne '1') { $env:BLOOD_CACHE_MAX_GB = '2' }
    Copy-Item -LiteralPath (Join-Path $source 'main.blood.in') -Destination 'main.blood'
    Copy-Item -LiteralPath (Join-Path $source 'package.blood.in') -Destination 'package.blood'
    Copy-Item -LiteralPath (Join-Path $source 'probe.cpp') -Destination 'probe.cpp'
    foreach ($verb in 'check', 'lint', 'test') {
        & $compiler $verb
        if ($LASTEXITCODE) { throw "Blood $verb failed with exit code $LASTEXITCODE" }
    }
    & $compiler build blood_probe.main -o probe.exe
    if ($LASTEXITCODE) { throw "Native build failed with exit code $LASTEXITCODE" }
    & .\probe.exe
    if ($LASTEXITCODE) { throw "Native Unicode round trip failed with exit code $LASTEXITCODE" }
    Write-Host 'Native Unicode round trip passed.'
} finally {
    $env:BLOOD_DB = $previousDb
    $env:BLOOD_CACHE_MAX_GB = $previousCacheLimit
    Pop-Location
    if ((Split-Path -Parent $probe) -eq $tmp -and (Split-Path -Leaf $probe) -like 'salty-abi-*') {
        Remove-Item -LiteralPath $probe -Recurse -Force
    }
}
