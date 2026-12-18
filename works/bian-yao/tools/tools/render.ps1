# b6duel safe render wrapper (Windows / PowerShell 7+)  — forked from manga/04_production/tools/render.ps1
#
#   pwsh -File tools/render.ps1 -Project samples/demo -OutDir out/selftest
#   pwsh -File tools/render.ps1 -Project samples/demo -OutDir out/selftest -ExtraArgs @("--only","p001_duel_color","--marks")
#
# Python renders in memory and streams every artifact as base64 frames on
# stdout; THIS script writes the bytes with [IO.File]::WriteAllBytes so the
# resulting PNG/PDF files are ordinary (non-EFS-encrypted) files readable by
# read_image, GDI, PyMuPDF, other agents and the user's desktop apps.
[CmdletBinding()]
param(
    [string]$Project = "samples/demo",
    [string]$OutDir = "out/selftest",
    [string[]]$ExtraArgs = @()
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$caller = (Get-Location).Path

function Resolve-Abs([string]$p, [string]$base) {
    if ([IO.Path]::IsPathRooted($p)) { return [IO.Path]::GetFullPath($p) }
    return [IO.Path]::GetFullPath((Join-Path $base $p))
}

$projAbs = Resolve-Abs $Project $caller
if (-not (Test-Path -LiteralPath $projAbs)) { $projAbs = Resolve-Abs $Project $root }
if (-not (Test-Path -LiteralPath $projAbs)) { throw "project directory not found: $Project" }
$outAbs = Resolve-Abs $OutDir $caller
$outAbs = $outAbs.TrimEnd('\', '/')
if (-not (Test-Path -LiteralPath $outAbs)) { New-Item -ItemType Directory -Force -Path $outAbs | Out-Null }

$python = (Get-Command python -ErrorAction Stop).Source
$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $python
$psi.WorkingDirectory = $root
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$psi.StandardOutputEncoding = [System.Text.Encoding]::ASCII
$psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
$psi.Environment["PYTHONIOENCODING"] = "utf-8"
foreach ($a in @("-m", "b6duel", "build", "--project", $projAbs, "--out", $outAbs, "--emit-stdout")) { $psi.ArgumentList.Add($a) }
foreach ($a in $ExtraArgs) { $psi.ArgumentList.Add([string]$a) }

$proc = [System.Diagnostics.Process]::Start($psi)
$errTask = $proc.StandardError.ReadToEndAsync()

$state = 0            # 0 = waiting header, 1 = collecting base64
$name = $null; $size = 0L; $sha = $null
$sb = [System.Text.StringBuilder]::new()
$count = 0
while ($null -ne ($line = $proc.StandardOutput.ReadLine())) {
    if ($state -eq 0) {
        if ($line.StartsWith("@@MANGAFILE@@ ")) {
            $parts = $line.Split(' ')
            if ($parts.Length -ne 4) { throw "bad frame header: $line" }
            $name = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($parts[1]))
            $size = [long]$parts[2]
            $sha = $parts[3]
            [void]$sb.Clear()
            $state = 1
        }
        elseif ($line.StartsWith("@@MANGADONE@@")) { }
        else { Write-Host "[protocol] unexpected line: $line" }
    }
    else {
        if ($line -eq "@@MANGAEND@@") {
            $bytes = [System.Convert]::FromBase64String($sb.ToString())
            if ($bytes.Length -ne $size) { throw "size mismatch for $name ($($bytes.Length) != $size)" }
            $dest = [System.IO.Path]::GetFullPath((Join-Path $outAbs $name))
            if (-not $dest.StartsWith($outAbs + [System.IO.Path]::DirectorySeparatorChar, [System.StringComparison]::OrdinalIgnoreCase)) {
                throw "unsafe output path: $name"
            }
            $dir = Split-Path -Parent $dest
            if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
            [System.IO.File]::WriteAllBytes($dest, $bytes)
            $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $dest).Hash.ToLowerInvariant()
            if ($actual -ne $sha.ToLowerInvariant()) { throw "sha256 mismatch after write for $name" }
            $count++
            Write-Output ("WROTE {0}  {1:N0} bytes  sha256={2}" -f $name, $bytes.Length, $sha.Substring(0, 12))
            $state = 0
        }
        else { [void]$sb.Append($line) }
    }
}
$proc.WaitForExit()
$errText = $errTask.GetAwaiter().GetResult()
if ($errText) { Write-Host ($errText.TrimEnd()) }
if ($proc.ExitCode -ne 0) { Write-Error "b6duel exited with code $($proc.ExitCode)"; exit $proc.ExitCode }
if ($state -ne 0) { Write-Error "truncated protocol stream"; exit 3 }
Write-Output ("DONE {0} file(s) -> {1}" -f $count, $outAbs)
