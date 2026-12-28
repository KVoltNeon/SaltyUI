[CmdletBinding()]
param(
    [string]$Destination,
    [string]$Archive
)

$ErrorActionPreference = 'Stop'
if (!$Destination) { $Destination = Join-Path $PSScriptRoot '..\..\..\SaltyUI-references\blood-0.0.25' }
$version = '0.0.25'
$url = "https://github.com/anomalyco/blood/releases/download/v$version/blood-$version-windows-x86_64.zip"
$archiveDigest = '5a1b0c39c73243f5371d05e60f9f9880255f1d8e3b5069a86c4c77f4bf81b914'
$binaryDigest = '14ed48d623421642edd0cbd16265f00714286f0c1ad4c347a70a129a9a9b8973'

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
