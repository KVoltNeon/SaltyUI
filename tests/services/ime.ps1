[CmdletBinding()]
param([string]$Blood)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
if (!$Blood) { $Blood = & (Join-Path $root 'tools\toolchain\install.ps1') }
$compiler = Get-Command $Blood -CommandType Application | Select-Object -First 1 -ExpandProperty Source
& powershell.exe -NoProfile -Command 'Get-WinUserLanguageList | Format-List LanguageTag,InputMethodTips'
$parent = (Get-Item -LiteralPath ([IO.Path]::GetTempPath())).FullName.TrimEnd('\')
$name = 'salty-ime-' + [guid]::NewGuid()
$stage = (New-Item -ItemType Directory -Path (Join-Path $parent $name)).FullName
$previousDb = $env:BLOOD_DB
$previousCacheLimit = $env:BLOOD_CACHE_MAX_GB
Push-Location -LiteralPath $stage
try {
    $env:BLOOD_DB = $null
    if ($previousCacheLimit -ne '1') { $env:BLOOD_CACHE_MAX_GB = '2' }
    foreach ($folder in 'native', 'src') {
        Copy-Item -LiteralPath (Join-Path $root $folder) -Destination $stage -Recurse
    }
    $manifest = [IO.File]::ReadAllText((Join-Path $root 'package.blood'))
    $manifest = $manifest.Replace('"native/window_win.cpp"', '"native/window_win.cpp", "ime_win.cpp"')
    [IO.File]::WriteAllText((Join-Path $stage 'package.blood'), $manifest)
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'ime.blood.in') -Destination 'ime.blood'
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'ime_win.cpp.in') -Destination 'ime_win.cpp'
    & $compiler build salty.ime_probe.main -o ime_probe.exe
    if ($LASTEXITCODE) { throw 'Could not build the temporary input probe.' }
    & .\ime_probe.exe
    if ($LASTEXITCODE) { throw "Input probe failed at step $LASTEXITCODE." }
    Write-Host 'WM_CHAR, WM_IME_CHAR, cancellation, end, capture, focus and passive MSAA role checks passed.'
} finally {
    $env:BLOOD_DB = $previousDb
    $env:BLOOD_CACHE_MAX_GB = $previousCacheLimit
    Pop-Location
    if ((Split-Path -Parent $stage) -eq $parent -and (Split-Path -Leaf $stage) -eq $name) {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
}
