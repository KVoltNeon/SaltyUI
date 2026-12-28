[CmdletBinding()]
param(
    [string]$Blood,
    [switch]$Verify,
    [switch]$Smoke,
    [ValidateSet("hello", "editor", "data", "workspace", "gallery", "atlas", "motion", "prism", "probe", "fairness")]
    [string[]]$Demos = @("hello", "editor", "data", "workspace", "gallery", "atlas", "motion", "prism", "probe", "fairness")
)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
$previousPath = $env:Path
try {
    if (!$Blood) { $Blood = & .\tools\toolchain\install.ps1 }
    $compiler = (Get-Command $Blood -CommandType Application).Source
    $version = & $compiler --version
    if ($LASTEXITCODE -or $version -notmatch '^blood 0\.0\.25\b') { throw "Expected BLOOD 0.0.25. Found $version" }
    $llvm = Join-Path $env:ProgramFiles 'LLVM\bin'
    if (Test-Path -LiteralPath (Join-Path $llvm 'clang.exe')) { $env:Path = "$llvm;$env:Path" }
    Write-Host $version
    New-Item build -ItemType Directory -Force | Out-Null
    if ($Smoke -or $Demos -contains 'atlas') {
        New-Item 'build\assets' -ItemType Directory -Force | Out-Null
        Copy-Item -LiteralPath 'assets\atlas' -Destination 'build\assets' -Recurse -Force
    }
    if ($Verify) {
        & .\tools\toolchain\verify.ps1 -Blood $compiler
        foreach ($verb in "check", "lint", "test") {
            & $compiler $verb
            if ($LASTEXITCODE) { throw "BLOOD $verb failed" }
        }
    }
    if ($Smoke) { $Demos = @("hello", "editor", "data", "workspace", "gallery", "atlas", "motion", "prism", "probe", "fairness") }
    foreach ($name in $Demos) {
        & $compiler build "salty.$name.main" -o "build/$name.exe"
        if ($LASTEXITCODE) { throw "$name failed to build" }
    }
    if ($Smoke) {
        & .\build\probe.exe
        if ($LASTEXITCODE) { throw "Native probe failed with exit $LASTEXITCODE" }
        & .\build\fairness.exe
        if ($LASTEXITCODE) { throw "Timer fairness check failed with exit $LASTEXITCODE" }
        & .\tests\services\accessibility.ps1
        & python .\tools\windows_smoke.py
        if ($LASTEXITCODE) { throw 'Windows smoke tests failed' }
    }
} finally {
    $env:Path = $previousPath
    Pop-Location
}
