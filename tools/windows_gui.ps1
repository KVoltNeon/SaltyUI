[CmdletBinding()]
param([switch]$Smoke)

# Work on copies only, before any signing. BLOOD's entry point and native imports
# stay intact. The GUI subsystem keeps Explorer from allocating a console.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$previousPath = $env:Path
Push-Location -LiteralPath $root
try {
    $llvm = Join-Path $env:ProgramFiles 'LLVM\bin'
    if (Test-Path -LiteralPath $llvm) { $env:Path = "$llvm;$env:Path" }
    $objcopy = (Get-Command llvm-objcopy.exe -CommandType Application -TotalCount 1).Source
    $readobj = (Get-Command llvm-readobj.exe -CommandType Application -TotalCount 1).Source
    New-Item -Path 'build\gui' -ItemType Directory -Force | Out-Null
    foreach ($name in 'hello', 'data', 'workspace', 'editor', 'gallery', 'atlas', 'motion', 'prism', 'console', 'library', 'preferences', 'sona') {
        $source = "build\$name.exe"
        $dest = "build\gui\$name.exe"
        if (!(Test-Path -LiteralPath $source)) { throw "Build the examples first. Missing $source" }
        & $objcopy --subsystem=windows $source $dest
        if ($LASTEXITCODE) { throw "Could not prepare $dest" }
        $head = & $readobj --file-headers $dest
        if ($LASTEXITCODE -or !($head -match 'Subsystem: IMAGE_SUBSYSTEM_WINDOWS_GUI ')) {
            throw "Unexpected subsystem in $dest"
        }
        Write-Host "Created $dest"
    }
    New-Item -Path 'build\gui\assets' -ItemType Directory -Force | Out-Null
    Copy-Item -LiteralPath 'assets\atlas', 'assets\sona' -Destination 'build\gui\assets' -Recurse -Force
    if ($Smoke) {
        & python tools/windows_smoke.py --gui
        if ($LASTEXITCODE) { throw "GUI subsystem smoke tests failed" }
    }
} finally {
    Pop-Location
    $env:Path = $previousPath
}
