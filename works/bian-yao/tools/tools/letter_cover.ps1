# 《变爻》彩封字艺/装帧安全落盘包装器（PowerShell 7+，纯 Pillow 渲染）
#   pwsh -NoProfile -File tools/letter_cover.ps1                 # 全量 → duel_manga/07_book/cover/out/
#   pwsh -NoProfile -File tools/letter_cover.ps1 -PreviewOnly    # 仅前封 1024x1536 预览 → duel_manga/scratch/production/cover_draft/preview.jpg
#   pwsh -NoProfile -File tools/letter_cover.ps1 -OutDir <dir>   # 指定输出目录（相对当前目录）
# Python 在内存渲染并在 stdout 输出 @@COVERFILE@@ 帧（base64 路径/字节/SHA-256），
# 本脚本解码后用 [IO.File]::WriteAllBytes 写普通文件并逐文件复验 SHA-256，避免 Python 直写被 EFS 透明加密。
[CmdletBinding()]
param(
    [string]$OutDir = "",
    [switch]$PreviewOnly
)
$ErrorActionPreference = "Stop"
$tools = $PSScriptRoot
$root = Split-Path -Parent $tools                 # duel_manga/04_production
$duel = Split-Path -Parent $root                  # duel_manga
$ws = Split-Path -Parent $duel
$caller = (Get-Location).Path
if ($OutDir) {
    $outAbs = if ([IO.Path]::IsPathRooted($OutDir)) { [IO.Path]::GetFullPath($OutDir) } else { [IO.Path]::GetFullPath((Join-Path $caller $OutDir)) }
} elseif ($PreviewOnly) {
    $outAbs = [IO.Path]::GetFullPath((Join-Path $duel "scratch\production\cover_draft"))
} else {
    $outAbs = [IO.Path]::GetFullPath((Join-Path $duel "07_book\cover\out"))
}

$python = (Get-Command python -ErrorAction Stop).Source
$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $python
$psi.WorkingDirectory = $root
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$psi.StandardOutputEncoding = [System.Text.Encoding]::ASCII
$psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
foreach ($a in @("tools/letter_cover.py", "--emit-stdout", "--out-dir", $outAbs)) { $psi.ArgumentList.Add($a) }
if ($PreviewOnly) { $psi.ArgumentList.Add("--preview-only") }
$proc = [System.Diagnostics.Process]::Start($psi)
$errTask = $proc.StandardError.ReadToEndAsync()

$state = 0; $name = $null; $size = 0L; $sha = $null; $count = 0
$sb = [System.Text.StringBuilder]::new(1048576)
while ($null -ne ($line = $proc.StandardOutput.ReadLine())) {
    if ($state -eq 0) {
        if ($line.StartsWith("@@COVERFILE@@ ")) {
            $parts = $line.Split(" ")
            if ($parts.Length -ne 4) { throw "bad COVERFILE header" }
            $name = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($parts[1]))
            $size = [long]$parts[2]; $sha = $parts[3]
            [void]$sb.Clear(); $state = 1
        } elseif ($line.StartsWith("@@COVERDONE@@")) { }
        elseif ($line.Trim()) { throw "unexpected protocol line: $line" }
    } else {
        if ($line -eq "@@COVEREND@@") {
            $bytes = [Convert]::FromBase64String($sb.ToString())
            if ($bytes.Length -ne $size) { throw "size mismatch for $name ($($bytes.Length) != $size)" }
            $dest = [IO.Path]::GetFullPath($name)
            if (-not $dest.StartsWith($outAbs + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw "unsafe output path: $name" }
            $dir = Split-Path -Parent $dest
            if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
            if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Force }
            [IO.File]::WriteAllBytes($dest, $bytes)
            $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $dest).Hash.ToLowerInvariant()
            if ($actual -ne $sha.ToLowerInvariant()) { throw "sha256 mismatch after write for $dest" }
            $count++
            Write-Output ("WROTE {0}  {1:N0} bytes  sha256={2}" -f $dest, $bytes.Length, $actual)
            $state = 0
        } else { [void]$sb.Append($line) }
    }
}
$proc.WaitForExit()
$errText = $errTask.GetAwaiter().GetResult()
if ($errText -and $proc.ExitCode -ne 0) { Write-Host $errText.TrimEnd() }
if ($proc.ExitCode -ne 0) { throw "letter_cover.py exited with code $($proc.ExitCode)" }
if ($state -ne 0) { throw "truncated protocol stream" }
if ($errText) { Write-Host $errText.TrimEnd() }
Write-Output ("DONE {0} file(s) -> {1}" -f $count, $outAbs)
