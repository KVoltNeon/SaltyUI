[CmdletBinding()]
param([string]$Blood, [switch]$Keep)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
if (!$Blood) { $Blood = & (Join-Path $root 'tools\toolchain\install.ps1') }
$compiler = Get-Command $Blood -CommandType Application -ErrorAction Stop |
    Select-Object -First 1 -ExpandProperty Source
$version = & $compiler --version
if ($LASTEXITCODE -or $version -notmatch '^blood 0\.0\.27\b') { throw "Expected Blood 0.0.27, got $version" }

function Confirm-DeniedCapability([string]$Manifest, [string]$Capability) {
    $ErrorActionPreference = 'Continue'
    $PSNativeCommandUseErrorActionPreference = $false
    [IO.File]::WriteAllText($appManifest, $Manifest)
    $output = & $compiler check 2>&1
    if (!$LASTEXITCODE -or ($output -join ' ') -notmatch [regex]::Escape($Capability)) {
        throw "Expected a capability denial for $Capability, got $output"
    }
    Write-Host "Observed expected refusal without $Capability."
}

$temporary = (Get-Item -LiteralPath ([IO.Path]::GetTempPath())).FullName.TrimEnd('\')
$name = 'salty-client-' + [guid]::NewGuid()
$workspace = (New-Item -ItemType Directory -Path (Join-Path $temporary $name)).FullName
$previousDb = $env:BLOOD_DB
$previousCacheLimit = $env:BLOOD_CACHE_MAX_GB
Push-Location -LiteralPath $workspace
try {
    $env:BLOOD_DB = $null
    if ($previousCacheLimit -ne '1') { $env:BLOOD_CACHE_MAX_GB = '2' }
    $library = (New-Item -ItemType Directory -Path 'salty').FullName
    $app = (New-Item -ItemType Directory -Path 'desk').FullName
    foreach ($directory in 'src', 'native') {
        Copy-Item -LiteralPath (Join-Path $root $directory) -Destination $library -Recurse
    }
    Copy-Item -LiteralPath (Join-Path $root 'package.blood') -Destination $library
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'workspace.blood.in') -Destination 'workspace.blood'
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'main.blood.in') -Destination (Join-Path $app 'main.blood')
    $appManifest = Join-Path $app 'package.blood'
    $manifest = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'package.blood.in'))
    try {
        Confirm-DeniedCapability ($manifest.Replace('allow_ffi: true', 'allow_ffi: false')) '.Ffi'
        Confirm-DeniedCapability ($manifest.Replace('caps: [.Fs]', 'caps: []')) '.Fs'
    } finally {
        [IO.File]::WriteAllText($appManifest, $manifest)
    }
    & $compiler check
    if ($LASTEXITCODE) { throw 'Consumer workspace type check failed.' }
    & $compiler lint desk
    if ($LASTEXITCODE) { throw 'Consumer lint failed.' }
    & $compiler test
    if ($LASTEXITCODE) { throw 'Consumer event test failed.' }
    & $compiler build desk.main -o counter.exe
    if ($LASTEXITCODE -or !(Test-Path -LiteralPath 'counter.exe' -PathType Leaf)) {
        throw 'BLOOD could not link the external Counter app.'
    }
    Write-Host 'External package check, client lint, headless activation and native link passed.'
    $docs = [IO.File]::ReadAllText((Join-Path $root 'docs\api.md'))
    $samples = [regex]::Matches($docs, '(?ms)^~~~blood\r?\n(.*?)^~~~\r?$')
    if ($samples.Count -ne 1) { throw 'Expected one counter example in docs/api.md.' }
    [IO.File]::WriteAllText((Join-Path $app 'main.blood'), $samples[0].Groups[1].Value)
    & $compiler build desk.main -o documented.exe
    if ($LASTEXITCODE -or !(Test-Path -LiteralPath 'documented.exe' -PathType Leaf)) {
        throw 'The API guide did not build as an independent application.'
    }
    Write-Host 'API guide linked as an external client.'
} finally {
    $env:BLOOD_DB = $previousDb
    $env:BLOOD_CACHE_MAX_GB = $previousCacheLimit
    Pop-Location
    if ($Keep) {
        Write-Host "Retained consumer workspace at $workspace"
    } elseif ((Split-Path -Parent $workspace) -eq $temporary -and (Split-Path -Leaf $workspace) -eq $name) {
        Remove-Item -LiteralPath $workspace -Recurse -Force
    }
}
