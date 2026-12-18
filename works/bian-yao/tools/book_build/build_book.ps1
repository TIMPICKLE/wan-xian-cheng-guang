# 《变爻》CHANGING LINES final book assembly wrapper (PowerShell 7+ / Windows, 60 interior pages, B6).
#
#   pwsh -NoProfile -File scripts/build_book.ps1 -Mode check     # inventory only (read-only)
#   pwsh -NoProfile -File scripts/build_book.ps1 -Mode selftest -LetteredDir ../scratch/production/selftest_t15/lettered
#       -> SYNTHETIC placeholder pages only -> default out: 07_book/final/selftest_synthetic/ (never official out_v1_0)
#   pwsh -NoProfile -File scripts/build_book.ps1 -Mode full       # OFFICIAL: requires duel_manga/06_pages/lettered/p01..p60.png
#       -> default out: 07_book/final/out_v1_0/ ; refuses --LetteredDir overrides
#
# Optional: -OutDir <dir>, -JpegQuality 92 (auto fallback 88/85 if main PDF >100MB), -SkipVerify.
#
# build_book.py streams every artifact as base64 frames on stdout; THIS script decodes each chunk and
# writes directly to a FileStream with [System.Security.Cryptography.IncrementalHash] (SHA-256), so
# large PDFs never accumulate in memory and the resulting files are ordinary, non-EFS-encrypted files.
# After a successful build it runs verify_book.py (read-only) and stores its JSON report beside the artifacts.
[CmdletBinding()]
param(
    [ValidateSet("check", "selftest", "full")]
    [string]$Mode = "check",
    [string]$OutDir = "",
    [int]$JpegQuality = 92,
    [double]$MaxMainMB = 100,
    [switch]$SkipVerify,
    [string]$LetteredDir = ""
)
$ErrorActionPreference = "Stop"
$scriptsDir = $PSScriptRoot
$bookDir = Split-Path -Parent $scriptsDir
$caller = (Get-Location).Path

function Resolve-Abs([string]$p, [string]$base) {
    if ([IO.Path]::IsPathRooted($p)) { return [IO.Path]::GetFullPath($p) }
    return [IO.Path]::GetFullPath((Join-Path $base $p))
}

$defaultOut = if ($Mode -eq "selftest") { Join-Path $bookDir 'final\selftest_synthetic' } else { Join-Path $bookDir 'final\out_v1_0' }
$finalDir = if ($OutDir) { (Resolve-Abs $OutDir $caller).TrimEnd('\', '/') } else { $defaultOut }
$python = (Get-Command python -ErrorAction Stop).Source
$env:PYTHONIOENCODING = "utf-8"

if ($Mode -eq "check") {
    $checkArgs = @((Join-Path $scriptsDir "build_book.py"), "--mode", "check")
    if ($LetteredDir) { $checkArgs += @("--lettered-dir", (Resolve-Abs $LetteredDir $caller)) }
    $env:PYTHONIOENCODING = "utf-8"
    & $python @checkArgs
    exit $LASTEXITCODE
}

$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $python
$psi.WorkingDirectory = $bookDir
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$psi.StandardOutputEncoding = [System.Text.Encoding]::ASCII
$psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
$psi.Environment["PYTHONIOENCODING"] = "utf-8"
$buildArgs = @((Join-Path $scriptsDir "build_book.py"), "--mode", $Mode, "--jpeg-quality", [string]$JpegQuality, "--max-main-mb", [string]$MaxMainMB, "--out-dir", $finalDir, "--emit-stdout")
if ($LetteredDir) { $buildArgs += @("--lettered-dir", (Resolve-Abs $LetteredDir $caller)) }
foreach ($a in $buildArgs) { [void]$psi.ArgumentList.Add($a) }
$proc = [System.Diagnostics.Process]::Start($psi)
$errTask = $proc.StandardError.ReadToEndAsync()

$state = 0            # 0 = waiting header, 1 = streaming file bytes
$name = $null; $size = 0L; $sha = $null; $dest = $null
$fs = $null; $hasher = $null; $written = 0L; $count = 0
$rootPrefix = $finalDir.TrimEnd('\', '/') + [System.IO.Path]::DirectorySeparatorChar
try {
    while ($null -ne ($line = $proc.StandardOutput.ReadLine())) {
        if ($state -eq 0) {
            if ($line.StartsWith("@@MANGAFILE@@ ")) {
                $parts = $line.Split(' ')
                if ($parts.Length -ne 4) { throw "bad frame header: $line" }
                $name = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($parts[1]))
                $size = [long]$parts[2]; $sha = $parts[3]
                $dest = [System.IO.Path]::GetFullPath((Join-Path $finalDir $name))
                if (-not $dest.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { throw "unsafe output path: $name" }
                $dir = Split-Path -Parent $dest
                if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
                $fs = [System.IO.File]::Open($dest, [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
                $hasher = [System.Security.Cryptography.IncrementalHash]::CreateHash([System.Security.Cryptography.HashAlgorithmName]::SHA256)
                $written = 0L
                $state = 1
            }
            elseif ($line.StartsWith("@@MANGADONE@@")) { }
            elseif ($line.Length -gt 0) { Write-Host "[protocol] $line" }
        }
        else {
            if ($line -eq "@@MANGAEND@@") {
                $fs.Flush(); $fs.Dispose(); $fs = $null
                $actual = [System.Convert]::ToHexString($hasher.GetHashAndReset()).ToLowerInvariant()
                $hasher.Dispose(); $hasher = $null
                if ($written -ne $size) { throw "size mismatch for $name ($written != $size)" }
                if ($actual -ne $sha.ToLowerInvariant()) { throw "sha256 mismatch for $name" }
                $count++
                Write-Output ("WROTE {0}  {1:N0} bytes  sha256={2}" -f $name, $written, $sha.Substring(0, 12))
                $state = 0
            }
            else {
                if ($line.Length -eq 0) { continue }
                $bytes = [System.Convert]::FromBase64String($line)
                $fs.Write($bytes, 0, $bytes.Length)
                $hasher.AppendData($bytes)
                $written += $bytes.Length
            }
        }
    }
}
finally {
    if ($fs) { $fs.Dispose() }
    if ($hasher) { $hasher.Dispose() }
}
$proc.WaitForExit()
$errText = $errTask.GetAwaiter().GetResult()
if ($errText) { Write-Host ($errText.TrimEnd()) }
if ($proc.ExitCode -ne 0) { Write-Error "build_book.py exited with code $($proc.ExitCode)"; exit $proc.ExitCode }
if ($state -ne 0) { Write-Error "truncated protocol stream"; exit 3 }
Write-Output ("BUILD DONE {0} file(s) -> {1}" -f $count, $finalDir)

if (-not $SkipVerify) {
    $reportName = "verification_report.json"
    $verifyArgs = @((Join-Path $scriptsDir "verify_book.py"), "--mode", $Mode, "--final-dir", $finalDir)
    if ($LetteredDir) { $verifyArgs += @("--lettered-dir", (Resolve-Abs $LetteredDir $caller)) }
    $verifyOut = & $python @verifyArgs
    $vcode = $LASTEXITCODE
    if ($verifyOut) {
        [System.IO.File]::WriteAllText((Join-Path $finalDir $reportName), (($verifyOut -join "`n") + "`n"), [System.Text.UTF8Encoding]::new($false))
        Write-Output ("REPORT {0} ({1:N0} bytes)" -f $reportName, (Get-Item -LiteralPath (Join-Path $finalDir $reportName)).Length)
    }
    if ($vcode -ne 0) { Write-Error "verify_book.py failed with code $vcode"; exit $vcode }
    Write-Output ("VERIFY OK -> {0}" -f (Join-Path $finalDir $reportName))
}
