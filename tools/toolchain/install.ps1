[CmdletBinding()]
param(
    [string]$Destination,
    [string]$Archive
)

$ErrorActionPreference = 'Stop'
if (!$Destination) { $Destination = Join-Path $PSScriptRoot '..\..\..\SaltyUI-references\blood-0.0.26' }
$version = '0.0.26'
$url = "https://github.com/anomalyco/blood/releases/download/v$version/blood-$version-windows-x86_64.zip"
$archiveDigest = '99ce754484151e748bb0a02d67c5e2889c25ba56f1b1a805a28bc4d96d3f3cbb'
$binaryDigest = '580804f535ec219689eb722b37f3d7e0c6d2265040b2dc7744290341782568a4'

function Confirm-BloodInstallation([string]$Root) {
    $exe = Join-Path $Root 'bin\blood.exe'
    if (!(Test-Path -LiteralPath $exe -PathType Leaf) -or
        !(Test-Path -LiteralPath (Join-Path $Root 'share\blood\std-store\sysroot.k2')) -or
        (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -ne $binaryDigest) {
        throw "Expected the complete Windows Blood $version release in $Root. Choose a fresh -Destination to reinstall."
    }
}

$target = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination))
if (!(Test-Path -LiteralPath $target)) {
    $parent = Split-Path -Parent $target
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
    $scratch = (New-Item -ItemType Directory -Path (Join-Path $parent ('blood-install-' + [guid]::NewGuid()))).FullName
    try {
        if (!$Archive) {
            $Archive = Join-Path $scratch 'release.zip'
            & curl.exe --fail --location --silent --show-error --retry 2 $url --output $Archive
            if ($LASTEXITCODE) { throw "Could not download $url" }
        }
        if ((Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash -ne $archiveDigest) {
            throw 'Unexpected SHA-256 for Blood archive.'
        }
        $stage = (New-Item -ItemType Directory -Path (Join-Path $scratch 'staged')).FullName
        & tar.exe -xf $Archive -C $stage
        if ($LASTEXITCODE) { throw 'Could not extract Blood archive.' }
        Confirm-BloodInstallation $stage
        [IO.Directory]::Move($stage, $target)
    } finally {
        if ((Split-Path -Parent $scratch) -eq $parent -and (Split-Path -Leaf $scratch) -like 'blood-install-*') {
            Remove-Item -LiteralPath $scratch -Recurse -Force
        }
    }
}
Confirm-BloodInstallation $target
Join-Path $target 'bin\blood.exe'
