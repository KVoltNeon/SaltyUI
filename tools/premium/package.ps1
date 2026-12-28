[CmdletBinding()]
param()
# Local evaluation build for x64 Windows. No signing or publication.
$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
Push-Location -LiteralPath $root
try {
    $compiler = & ./tools/toolchain/install.ps1
    $distribution = Split-Path -Parent (Split-Path -Parent $compiler)
    $output = Join-Path $root 'build\Atlas-win-x64.zip'
    New-Item -Path build -ItemType Directory -Force | Out-Null
    $stage = (New-Item -Path (Join-Path $root ("build\atlas-package-" + [guid]::NewGuid())) -ItemType Directory).FullName
    try {
        & ./build.ps1 -Demos atlas -Blood $compiler
        $objcopy = Join-Path $env:ProgramFiles 'LLVM\bin\llvm-objcopy.exe'
        if (!(Test-Path -LiteralPath $objcopy)) { $objcopy = (Get-Command llvm-objcopy.exe).Source }
        & $objcopy --subsystem=windows build/atlas.exe (Join-Path $stage 'Atlas.exe')
        if ($LASTEXITCODE) { throw 'Failed to set the GUI subsystem' }
        New-Item (Join-Path $stage 'assets\atlas') -ItemType Directory -Force | Out-Null
        foreach ($index in 0..6) {
            Copy-Item -LiteralPath "assets\atlas\$index.jpg" -Destination (Join-Path $stage 'assets\atlas')
        }
        foreach ($name in 'LICENSE', 'THIRD-PARTY-NOTICES.md', 'UNICODE-LICENSE.txt') {
            Copy-Item -LiteralPath (Join-Path $distribution $name) -Destination (Join-Path $stage "BLOOD-$name")
        }
        Copy-Item -LiteralPath LICENSE,NOTICE.md -Destination $stage
        Copy-Item -LiteralPath inventory/rune/LICENSE -Destination (Join-Path $stage 'RUNE-LICENSE')
        Copy-Item -LiteralPath inventory/gpui/notices/LICENSE-APACHE -Destination (Join-Path $stage 'GPUI-LICENSE')
        Copy-Item -LiteralPath tools/premium/Atlas.txt -Destination $stage
        Compress-Archive -Path "$stage\*" -DestinationPath $output -Force
        Get-FileHash -Algorithm SHA256 -LiteralPath $output
    } finally {
        if ((Split-Path -Parent $stage) -eq (Join-Path $root 'build') -and
            (Split-Path -Leaf $stage) -like 'atlas-package-*') {
            Remove-Item -LiteralPath $stage -Recurse -Force
        }
    }
} finally {
    Pop-Location
}
