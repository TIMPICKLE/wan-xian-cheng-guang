# Generic safe runner for Python tools that stream artifacts with the base64 frame protocol.
#
#   pwsh -NoProfile -File tools/safe_run.ps1 -Script tools/detect_bubbles.py -OutDir ../07_book/bubble_checks `
#        -ExtraArgs @("../../00_captain/pilot/page-bubbles-test.png","--json-name","page-bubbles-test.detect.json","--preview-name","page-bubbles-test.annotated.jpg")
#
# The script is executed from 04_production (so relative input paths resolve there) and receives
# `--emit-stdout`; stdout frames are decoded and written by PowerShell [IO.File]::WriteAllBytes
# (plain, non-EFS-encrypted files) with SHA-256 verification.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [string[]]$ExtraArgs = @(),
    [string]$WorkDir = ""
)
$ErrorActionPreference = "Stop"
$prodDir = Split-Path -Parent $PSScriptRoot
$caller = (Get-Location).Path

function Resolve-Abs([string]$p, [string]$base) {
    if ([IO.Path]::IsPathRooted($p)) { return [IO.Path]::GetFullPath($p) }
    return [IO.Path]::GetFullPath((Join-Path $base $p))
}

$outAbs = (Resolve-Abs $OutDir $caller).TrimEnd('\', '/')
if (-not (Test-Path -LiteralPath $outAbs)) { New-Item -ItemType Directory -Force -Path $outAbs | Out-Null }
$scriptAbs = Resolve-Abs $Script $caller
if (-not (Test-Path -LiteralPath $scriptAbs)) { $scriptAbs = Resolve-Abs $Script $prodDir }
if (-not (Test-Path -LiteralPath $scriptAbs)) { throw "script not found: $Script" }
$workAbs = if ($WorkDir) { Resolve-Abs $WorkDir $caller } else { $prodDir }
$python = (Get-Command python -ErrorAction Stop).Source

$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $python
$psi.WorkingDirectory = $workAbs
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$psi.StandardOutputEncoding = [System.Text.Encoding]::ASCII
$psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
$psi.Environment["PYTHONIOENCODING"] = "utf-8"
[void]$psi.ArgumentList.Add($scriptAbs)
foreach ($a in $ExtraArgs) { [void]$psi.ArgumentList.Add([string]$a) }
if (-not ($ExtraArgs -contains "--emit-stdout")) { [void]$psi.ArgumentList.Add("--emit-stdout") }

$proc = [System.Diagnostics.Process]::Start($psi)
$errTask = $proc.StandardError.ReadToEndAsync()
$state = 0; $name = $null; $size = 0L; $sha = $null
$sb = [System.Text.StringBuilder]::new()
$count = 0
$rootPrefix = $outAbs + [System.IO.Path]::DirectorySeparatorChar
while ($null -ne ($line = $proc.StandardOutput.ReadLine())) {
    if ($state -eq 0) {
        if ($line.StartsWith("@@MANGAFILE@@ ")) {
            $parts = $line.Split(' ')
            if ($parts.Length -ne 4) { throw "bad frame header: $line" }
            $name = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($parts[1]))
            $size = [long]$parts[2]; $sha = $parts[3]
            [void]$sb.Clear(); $state = 1
        }
        elseif ($line.StartsWith("@@MANGADONE@@")) { }
        else { Write-Host "[protocol] unexpected line: $line" }
    }
    else {
        if ($line -eq "@@MANGAEND@@") {
            $bytes = [System.Convert]::FromBase64String($sb.ToString())
            if ($bytes.Length -ne $size) { throw "size mismatch for $name ($($bytes.Length) != $size)" }
            $dest = [System.IO.Path]::GetFullPath((Join-Path $outAbs $name))
            if (-not $dest.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { throw "unsafe output path: $name" }
            $dir = Split-Path -Parent $dest
            if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
            [System.IO.File]::WriteAllBytes($dest, $bytes)
            $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $dest).Hash.ToLowerInvariant()
            if ($actual -ne $sha.ToLowerInvariant()) { throw "sha256 mismatch after write for $name" }
            $count++
            Write-Output ("WROTE {0}  {1:N0} bytes" -f $name, $bytes.Length)
            $state = 0
        }
        else { [void]$sb.Append($line) }
    }
}
$proc.WaitForExit()
$errText = $errTask.GetAwaiter().GetResult()
if ($errText) { Write-Host ($errText.TrimEnd()) }
if ($proc.ExitCode -ne 0) { Write-Error "script exited with code $($proc.ExitCode)"; exit $proc.ExitCode }
if ($state -ne 0) { Write-Error "truncated protocol stream"; exit 3 }
Write-Output ("DONE {0} file(s) -> {1}" -f $count, $outAbs)
