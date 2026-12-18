# 《变爻》整页字艺/决斗 UI 渲染器 —— 安全落盘包装器（PowerShell 7+）
#   pwsh -NoProfile -File tools/render_page.ps1 -Spec samples/selftest_duel/page.json
#   pwsh -NoProfile -File tools/render_page.ps1 -Spec <page.json> -Out out/some_page.png
#   （-Out 相对当前目录；省略时用 JSON 的 out，相对 04_production/；再省略则 out/page_NNN.jpg）
# Python 只在内存渲染，stdout 输出:  PAGEFILE <base64(绝对输出路径)> <字节数> <sha256>\n<base64 图像>
# 本脚本解码并用 [IO.File]::WriteAllBytes 写普通文件，避免本机 Python 直写被透明 EFS 加密。
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Spec,
    [string]$Out = ""
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$caller = (Get-Location).Path

function Resolve-Input([string]$p, [string]$base) {
    if ([IO.Path]::IsPathRooted($p)) { return [IO.Path]::GetFullPath($p) }
    $a = [IO.Path]::GetFullPath((Join-Path $base $p))
    if (Test-Path -LiteralPath $a) { return $a }
    return [IO.Path]::GetFullPath((Join-Path $root $p))
}
$specAbs = Resolve-Input $Spec $caller

$python = (Get-Command python -ErrorAction Stop).Source
$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $python
$psi.WorkingDirectory = $root
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$psi.StandardOutputEncoding = [System.Text.Encoding]::ASCII
$psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
foreach ($a in @("tools/render_page.py", "--spec", $specAbs, "--emit-stdout")) { $psi.ArgumentList.Add($a) }
if ($Out) {
    $outAbs = if ([IO.Path]::IsPathRooted($Out)) { [IO.Path]::GetFullPath($Out) } else { [IO.Path]::GetFullPath((Join-Path $caller $Out)) }
    $psi.ArgumentList.Add("--out"); $psi.ArgumentList.Add($outAbs)
}
$proc = [System.Diagnostics.Process]::Start($psi)
$errTask = $proc.StandardError.ReadToEndAsync()
$text = $proc.StandardOutput.ReadToEnd()
$proc.WaitForExit()
$errText = $errTask.GetAwaiter().GetResult()
if ($proc.ExitCode -ne 0) {
    if ($errText) { Write-Host $errText.TrimEnd() }
    throw "render_page.py exited with code $($proc.ExitCode)"
}
$lines = $text -split "`n", 2
$head = $lines[0].Trim().Split(" ")
if ($head.Length -ne 4 -or $head[0] -ne "PAGEFILE") { throw "bad render_page protocol header: $($lines[0])" }
$dest = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($head[1]))
$size = [long]$head[2]; $sha = $head[3]
$bytes = [Convert]::FromBase64String($lines[1].Trim())
if ($bytes.Length -ne $size) { throw "size mismatch for $dest ($($bytes.Length) != $size)" }
$dir = Split-Path -Parent $dest
if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Force }
[IO.File]::WriteAllBytes($dest, $bytes)
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $dest).Hash.ToLowerInvariant()
if ($actual -ne $sha.ToLowerInvariant()) { throw "sha256 mismatch after write for $dest" }
if ($errText) { foreach ($ln in $errText.Trim().Split("`n")) { try { $m = $ln | ConvertFrom-Json; Write-Host ("[render_page] page {0} -> {1} | {2} bytes | {3} | bubbles {4} | ui {5}" -f $m.page, $m.out, $m.bytes, $m.format, ($m.bubbles -join ","), ($m.ui -join ",")) } catch { Write-Host $ln } } }
Write-Output ("WROTE {0}  {1:N0} bytes  sha256={2}" -f $dest, $bytes.Length, $actual)
