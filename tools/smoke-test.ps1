<#
    Unity 工程冒烟测试：等 license 到位后，用 batchmode 打开工程、完成首次导入，
    再把日志里的编译/导入错误汇总成报告。

    用法：
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\smoke-test.ps1
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\smoke-test.ps1 -WaitMinutes 45
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\smoke-test.ps1 -SkipWait
#>
param(
    [int]$WaitMinutes = 45,
    [switch]$SkipWait,
    [string]$Editor = "D:\Unity\6000.0.30f1\Editor\Unity.exe"
)

$ErrorActionPreference = "Continue"
$project = "D:\Live2D\Azure-Gravure"
$logDir = "D:\Live2D\logs"
$log = Join-Path $logDir "smoke-import.log"
$report = Join-Path $logDir "smoke-test.md"
# Unity 6 的 Personal license 有两种落盘形式：老式 ULF，或 Hub 登录后的 entitlement 文件
$lic2 = "$env:LOCALAPPDATA\Unity\licenses\UnityEntitlementLicense.xml"
function Test-License { (Test-Path "$env:PROGRAMDATA\Unity\Unity_lic.ulf") -or (Test-Path $lic2) }

New-Item -ItemType Directory -Force -Path $logDir | Out-Null

if (-not (Test-Path $Editor)) { throw "找不到编辑器: $Editor" }

if (-not $SkipWait) {
    Write-Host "等待 license（最多 $WaitMinutes 分钟）…"
    $deadline = (Get-Date).AddMinutes($WaitMinutes)
    while (-not (Test-License) -and (Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 10
    }
    if (-not (Test-License)) {
        Write-Host "超时：仍未检测到 Unity license，跳过导入测试。"
        exit 2
    }
    Write-Host "检测到 Unity license（ULF 或 entitlement）"
}

Write-Host "开始 batchmode 导入（首次会拉包，可能 5–20 分钟）…"
$start = Get-Date
$p = Start-Process -FilePath $Editor `
    -ArgumentList '-batchmode', '-quit', '-nographics', '-projectPath', $project, '-logFile', $log `
    -PassThru -NoNewWindow
if (-not $p.WaitForExit(3600000)) {
    Write-Host "导入超时（60 分钟），强制结束。"
    Stop-Process -Id $p.Id -Force
}
$elapsed = (Get-Date) - $start
$exit = $p.ExitCode

$text = if (Test-Path $log) { Get-Content $log -Raw } else { "" }
$compileErrors = [regex]::Matches($text, "error CS\d+").Count
$scriptErrors = [regex]::Matches($text, "Scripts have compiler errors").Count
$nullRefs = [regex]::Matches($text, "NullReferenceException").Count
$aborted = [regex]::Matches($text, "Aborting batchmode due to failure").Count
$licenseOk = [regex]::Matches($text, "No valid Unity Editor license").Count -eq 0

$lines = @(
    "# 冒烟测试报告",
    "",
    "| 项 | 值 |",
    "|---|---|",
    "| 编辑器 | $(Split-Path $Editor -Leaf) |",
    "| 退出码 | $exit |",
    "| 耗时 | $([math]::Round($elapsed.TotalMinutes,1)) 分钟 |",
    "| license 正常 | $licenseOk |",
    "| 编译错误 (error CS) | $compileErrors |",
    "| Scripts have compiler errors | $scriptErrors |",
    "| 批处理中止 | $aborted |",
    "| NullReferenceException | $nullRefs |",
    "",
    "日志：``$log``",
    "",
    "## 关键行",
    ""
)
$text -split "`n" | Where-Object { $_ -match 'error CS|Exception|Aborting|license|Package|Compilation' } |
    Select-Object -Last 40 | ForEach-Object { $lines += "- " + $_.Trim() }

$lines | Set-Content -Path $report -Encoding utf8
Write-Host "报告已写: $report"
Write-Host "编译错误: $compileErrors  异常: $nullRefs  退出码: $exit"
exit $exit

