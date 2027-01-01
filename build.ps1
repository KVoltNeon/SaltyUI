[CmdletBinding()]
param(
    [string]$Blood,
    [switch]$Verify,
    [switch]$Smoke,
    [ValidateSet("hello", "editor", "data", "workspace", "gallery", "atlas", "motion", "prism", "console", "library", "preferences", "probe", "fairness", "sona")]
    [string[]]$Demos = @("hello", "editor", "data", "workspace", "gallery", "atlas", "motion", "prism", "console", "library", "preferences", "probe", "fairness", "sona"),
    [ValidateRange(1, 3)]
    [int]$Jobs = [Math]::Min(3, [Environment]::ProcessorCount)
)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
$previousPath = $env:Path
$previousCacheLimit = $env:BLOOD_CACHE_MAX_GB
try {
    if ($previousCacheLimit -ne '1') { $env:BLOOD_CACHE_MAX_GB = '2' }
    if (!$Blood) { $Blood = & .\tools\toolchain\install.ps1 }
    $compiler = (Get-Command $Blood -CommandType Application).Source
    $version = & $compiler --version
    if ($LASTEXITCODE -or $version -notmatch '^blood 0\.0\.30\b') { throw "Expected BLOOD 0.0.30. Found $version" }
    $llvm = Join-Path $env:ProgramFiles 'LLVM\bin'
    if (Test-Path -LiteralPath (Join-Path $llvm 'clang.exe')) { $env:Path = "$llvm;$env:Path" }
    Write-Host $version
    New-Item build -ItemType Directory -Force | Out-Null
    if ($Smoke -or $Demos -contains "sona") {
        New-Item build\assets -ItemType Directory -Force | Out-Null
        Copy-Item -LiteralPath 'assets\sona' -Destination 'build\assets' -Recurse -Force
    }
    if ($Smoke -or $Demos -contains 'atlas' -or $Demos -contains 'library') {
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
    if ($Smoke) { $Demos = @("hello", "editor", "data", "workspace", "gallery", "atlas", "motion", "prism", "console", "library", "preferences", "probe", "fairness", "sona") }
    # Explicit databases conflict with --slot. Repeated names share an output path.
    if ($env:BLOOD_DB -or @($Demos | Sort-Object -Unique).Count -lt $Demos.Count) { $Jobs = 1 }
    if ($Jobs -eq 1 -or $Demos.Count -le 1) {
        foreach ($name in $Demos) {
            & $compiler build "salty.$name.main" -o "build/$name.exe"
            if ($LASTEXITCODE) { throw "$name failed to build" }
        }
    } else {
        # Reuse a separate BLOOD workspace store per worker. Drain the whole
        # batch even on failure before returning or starting desktop checks.
        for ($i = 0; $i -lt $Demos.Count; $i += $Jobs) {
            $workers = [ordered]@{}
            try {
                for ($slot = 0; $slot -lt $Jobs -and $i + $slot -lt $Demos.Count; $slot++) {
                    $name = $Demos[$i + $slot]
                    $start = [Diagnostics.ProcessStartInfo]@{
                        FileName = $compiler
                        Arguments = "--slot demo$slot build salty.$name.main -o build/$name.exe"
                        WorkingDirectory = $PSScriptRoot
                        UseShellExecute = $false
                        WindowStyle = 'Hidden'
                        CreateNoWindow = $true
                        RedirectStandardOutput = $true
                        RedirectStandardError = $true
                    }
                    $process = [Diagnostics.Process]::Start($start)
                    # Drain both pipes concurrently so diagnostics cannot block the compiler.
                    $workers[$name] = @{
                        Process = $process
                        Output = $process.StandardOutput.ReadToEndAsync()
                        Errors = $process.StandardError.ReadToEndAsync()
                    }
                }
            } finally {
                foreach ($worker in $workers.Values) {
                    $worker.Process.WaitForExit()
                    $worker.ExitCode = $worker.Process.ExitCode
                    $worker.Process.Dispose()
                }
            }
            $failed = @()
            foreach ($name in $workers.Keys) {
                $worker = $workers[$name]
                if ($worker.Output.Result) { Write-Host $worker.Output.Result -NoNewline }
                if ($worker.Errors.Result) { [Console]::Error.Write($worker.Errors.Result) }
                if ($worker.ExitCode) { $failed += $name }
            }
            if ($failed.Count) { throw "$($failed -join ', ') failed to build" }
        }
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
    $env:BLOOD_CACHE_MAX_GB = $previousCacheLimit
    $env:Path = $previousPath
    Pop-Location
}
