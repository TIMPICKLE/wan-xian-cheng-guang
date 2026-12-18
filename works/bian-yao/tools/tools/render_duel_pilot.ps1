# 《变爻》最小字艺自检 —— 安全落盘包装器（PowerShell 7+）
# 用法（在 duel_manga/04_production 下）:
#   pwsh -File tools/render_duel_pilot.ps1
#   pwsh -File tools/render_duel_pilot.ps1 -Src path/to/1024x1536.png -Out out/selftest.jpg
# Python 只在内存里渲染并把 JPEG 以 base64 打到 stdout；本脚本用 [IO.File]::WriteAllBytes
# 写普通文件，避免 Python 直写在此 Windows 主机被透明 EFS 加密（read_image / 浏览器读不了）。
[CmdletBinding()]
param(
    [string]$Src = "",
    [string]$Out = "out/selftest.jpg"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not $Src) { $Src = [IO.Path]::GetFullPath((Join-Path $root "..\03_art\pilot\pilot_p1_source_street_yao_awakening_v1.png")) }
elseif (-not [IO.Path]::IsPathRooted($Src)) { $Src = [IO.Path]::GetFullPath((Join-Path (Get-Location).Path $Src)) }
if (-not [IO.Path]::IsPathRooted($Out)) { $Out = Join-Path $root $Out }
$Out = [IO.Path]::GetFullPath($Out)

$python = (Get-Command python -ErrorAction Stop).Source
$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $python
$psi.WorkingDirectory = $root
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$psi.StandardOutputEncoding = [System.Text.Encoding]::ASCII
$psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
foreach ($a in @("tools/render_duel_pilot.py", "--src", $Src, "--emit-stdout")) { $psi.ArgumentList.Add($a) }
$proc = [System.Diagnostics.Process]::Start($psi)
$b64 = $proc.StandardOutput.ReadToEnd()
$err = $proc.StandardError.ReadToEnd()
$proc.WaitForExit()
if ($proc.ExitCode -ne 0) { throw "render_duel_pilot.py failed ($($proc.ExitCode)): $err" }

$bytes = [Convert]::FromBase64String($b64.Trim())
$dir = Split-Path -Parent $Out
if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
if (Test-Path -LiteralPath $Out) { Remove-Item -LiteralPath $Out -Force }
[IO.File]::WriteAllBytes($Out, $bytes)
$hash = (Get-FileHash -LiteralPath $Out -Algorithm SHA256).Hash.ToLower()
Write-Output ("selftest page -> {0} | {1} bytes | sha256 {2}" -f $Out, $bytes.Length, $hash)
