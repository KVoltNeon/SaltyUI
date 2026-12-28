[CmdletBinding()]
param(
    [string]$Checkout,
    [switch]$Offline,
    [switch]$FrameProfile,
    [ValidateRange(1, 64)][int]$Jobs = 4
)

# Build the optional reference application using Rune's pinned Cargo.lock,
# release profile and the same feature set as the hello reference.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..')).Path
if (!$Checkout) { $Checkout = Join-Path (Split-Path -Parent $root) 'SaltyUI-references\rune' }
$ref = (Resolve-Path -LiteralPath $Checkout).Path
if ($ref -eq $root -or $ref.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Keep the upstream Rune checkout outside SaltyUI.'
}
$pins = Get-Content -Raw -LiteralPath (Join-Path $root 'upstream.lock.json') | ConvertFrom-Json
if ((& git -C $ref rev-parse HEAD) -ne $pins.rune.rev) {
    throw "Use the pinned Rune revision $($pins.rune.rev)."
}
$changes = & git -C $ref status --porcelain
if ($LASTEXITCODE -or $changes) { throw "Expected a clean checkout at $ref." }
$target = 'salty_premium'
$options = @('build', '--locked', '--release', '-j', "$Jobs", '-p', 'hello')
if ($FrameProfile) {
    $target = 'salty_premium_profile'
    $options += @('--features', 'rune/frame-profile')
}
if ($Offline) { $options += '--offline' }
$options += @('--example', $target, '--target-dir', (Join-Path $ref 'target'))
$fixture = Join-Path $PSScriptRoot 'premium.rs.in'
$digest = (Get-FileHash -LiteralPath $fixture -Algorithm SHA256).Hash
$folder = Join-Path $ref 'examples\hello\examples'
$staged = Join-Path $folder "$target.rs"
$created = $false
$copied = $false
Push-Location -LiteralPath $ref
try {
    $version = & rustc --version
    if ($LASTEXITCODE -or $version -notmatch '^rustc 1\.99\.1 ') {
        throw "Expected the checkout's Rust 1.99.1 toolchain. Found $version"
    }
    if (!(Test-Path -LiteralPath $folder)) {
        New-Item -ItemType Directory -Path $folder | Out-Null
        $created = $true
    }
    [IO.File]::Copy($fixture, $staged, $false)
    $copied = $true
    & cargo @options
    if ($LASTEXITCODE) { throw 'Rune release build failed.' }
    $binary = Join-Path $ref "target\release\examples\$target.exe"
    if (!(Test-Path -LiteralPath $binary -PathType Leaf)) { throw "Expected $binary" }
    $binary
} finally {
    Pop-Location
    if ($copied -and (Test-Path -LiteralPath $staged) -and
        (Get-FileHash -LiteralPath $staged -Algorithm SHA256).Hash -eq $digest) {
        Remove-Item -LiteralPath $staged
    }
    if ($created -and !(Get-ChildItem -LiteralPath $folder -Force)) {
        [IO.Directory]::Delete($folder, $false)
    }
}
