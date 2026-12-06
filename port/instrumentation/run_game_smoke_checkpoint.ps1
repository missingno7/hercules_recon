param(
    [Parameter(Mandatory = $true)]
    [string]$BuildDirectory,
    [Parameter(Mandatory = $true)]
    [string]$Assets,
    [string]$Configuration = "RelWithDebInfo",
    # ENG1 out-of-object reads: playable diagnostic (default) or strict per-value guards.
    [ValidateSet("playable", "strict")]
    [string]$ReadPolicy = "playable"
)

$ErrorActionPreference = "Stop"
$env:MSBUILDDISABLENODEREUSE = "1"
$repository = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$buildRoot = (Resolve-Path $BuildDirectory).Path
$cachePath = Join-Path $buildRoot "CMakeCache.txt"
$cmake = $null
if (Test-Path -LiteralPath $cachePath) {
    $commandLine = Select-String -LiteralPath $cachePath -Pattern '^CMAKE_COMMAND:INTERNAL=' | Select-Object -First 1
    if ($commandLine) {
        $cmake = $commandLine.Line.Substring('CMAKE_COMMAND:INTERNAL='.Length)
    }
}
if (-not $cmake) {
    $cmake = (Get-Command cmake -ErrorAction SilentlyContinue).Source
}
if (-not $cmake -or -not (Test-Path -LiteralPath $cmake)) {
    throw "CMake executable not found on PATH or in $buildRoot\CMakeCache.txt"
}
$gameSmoke = Select-String -LiteralPath $cachePath -Pattern '^HERCULES_BUILD_GAME_SMOKE:BOOL=ON$' | Select-Object -First 1
$gapLine = Select-String -LiteralPath $cachePath -Pattern '^HERCULES_ENG1_GAP_LINK_LOG:FILEPATH=' | Select-Object -First 1
if (-not $gameSmoke -or -not $gapLine) {
    throw "Configure $buildRoot with HERCULES_BUILD_GAME_SMOKE=ON and HERCULES_ENG1_GAP_LINK_LOG first"
}
$gapLog = $gapLine.Line.Substring('HERCULES_ENG1_GAP_LINK_LOG:FILEPATH='.Length)
if (-not [System.IO.Path]::IsPathRooted($gapLog)) {
    $gapLog = [System.IO.Path]::GetFullPath((Join-Path $repository $gapLog))
}
$outputRoot = Join-Path $repository "work/sit1"
$summaryPath = Join-Path $outputRoot "smoke_summary.json"
$sheetsPath = Join-Path $outputRoot "sheets"

function Invoke-CMakeLogged([string[]]$Arguments, [string]$LogPath) {
    $startInfo = New-Object System.Diagnostics.ProcessStartInfo
    $startInfo.FileName = $cmake
    $startInfo.Arguments = (($Arguments | ForEach-Object { '"' + $_ + '"' }) -join ' ')
    $startInfo.WorkingDirectory = $repository
    $startInfo.UseShellExecute = $false
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $startInfo.CreateNoWindow = $true

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $startInfo
    $process.Start() | Out-Null
    $stdout = $process.StandardOutput.ReadToEndAsync()
    $stderr = $process.StandardError.ReadToEndAsync()
    $process.WaitForExit()
    $combined = $stdout.Result + [Environment]::NewLine + $stderr.Result
    [System.IO.File]::WriteAllText($LogPath, $combined, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    $code = $process.ExitCode
    $process.Dispose()
    return $code
}

$exitCode = 0
Push-Location $repository
try {
    New-Item -ItemType Directory -Force -Path $outputRoot | Out-Null
    New-Item -ItemType Directory -Force -Path (Split-Path $gapLog -Parent) | Out-Null
    $auditDll = Join-Path $buildRoot "$Configuration\hercules_eng1_probe_link_audit.dll"
    if (Test-Path -LiteralPath $auditDll) {
        Remove-Item -LiteralPath $auditDll -Force
    }
    $auditExit = Invoke-CMakeLogged @("--build", $buildRoot, "--config", $Configuration, "--target", "hercules_eng1_probe_link_audit", "--parallel", "1", "--", "/nodeReuse:false") $gapLog
    $auditText = [System.IO.File]::ReadAllText($gapLog)
    if ($auditExit -ne 0 -and $auditText -notmatch 'LNK1120:\s+\d+\s+unresolved externals?') {
        throw "ENG1 raw link audit failed outside its unresolved-symbol result (exit $auditExit); see $gapLog"
    }

    & $cmake --build $buildRoot --config $Configuration --target hercules_game_smoke --parallel 1 -- /nodeReuse:false
    $exitCode = $LASTEXITCODE
    if ($exitCode -eq 0) {
        $probe = Join-Path $buildRoot "smoke\$Configuration\hercules_game_smoke.exe"
        & python -B port/instrumentation/capture_eng1_init.py $probe --assets $Assets `
            --game-smoke --smoke-ticks 3000 --input-tape mixed --read-policy $ReadPolicy `
            --output $summaryPath --sheets-dir $sheetsPath
        $exitCode = $LASTEXITCODE
    }
}
finally {
    Pop-Location
}
exit $exitCode
