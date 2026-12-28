[CmdletBinding()]
param([string]$ReferenceRoot)

# Optional comparison tooling. This script never runs as part of the BLOOD build.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
if (!$ReferenceRoot) { $ReferenceRoot = Join-Path (Split-Path -Parent $root) 'SaltyUI-references' }
$reference = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ReferenceRoot))
if ($reference -eq $root -or $reference.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Use a reference directory outside the SaltyUI checkout.'
}
$pins = Get-Content -LiteralPath (Join-Path $root 'upstream.lock.json') -Raw | ConvertFrom-Json
$fixture = Join-Path $root 'benchmarks\fixtures\gpui.rs.in'
$digest = (Get-FileHash -Algorithm SHA256 -LiteralPath $fixture).Hash
foreach ($project in 'rune', 'gpui') {
    $pin = $pins.$project
    $path = Join-Path $reference $project
    $repo = "https://github.com/$($pin.repo).git"
    if (!(Test-Path -LiteralPath $path)) {
        & git clone --no-checkout --filter=blob:none $repo $path
        if ($LASTEXITCODE) { throw "Could not clone $repo" }
        & git -C $path switch --detach $pin.rev
        if ($LASTEXITCODE) { throw "Could not select $($pin.rev)" }
    }
    if ((& git -C $path rev-parse HEAD) -ne $pin.rev) {
        throw "Expected $project at $($pin.rev). Supply a fresh -ReferenceRoot to preserve existing work."
    }
    $changes = & git -C $path status --porcelain
    if ($LASTEXITCODE -or $changes) { throw "Use a clean comparison checkout at $path" }
    Push-Location -LiteralPath $path
    try {
        & rustc --version
        if ($LASTEXITCODE) { throw 'A Rust toolchain is required for upstream comparisons.' }
        if ($project -eq 'rune') {
            & cargo build --locked --release -j 4 -p hello
            if ($LASTEXITCODE) { throw 'Rune build failed.' }
        } else {
            $example = Join-Path $path 'crates\gpui\examples\salty_lights.rs'
            [IO.File]::Copy($fixture, $example, $false)
            try {
                & cargo build --locked --release -j 3 -p gpui --example salty_lights
                if ($LASTEXITCODE) { throw 'GPUI fixture build failed.' }
            } finally {
                if ((Test-Path -LiteralPath $example) -and (Get-FileHash -LiteralPath $example).Hash -eq $digest) {
                    Remove-Item -LiteralPath $example
                }
            }
        }
    } finally {
        Pop-Location
    }
}
