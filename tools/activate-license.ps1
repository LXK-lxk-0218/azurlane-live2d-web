<#
    Unity license 相关的两个动作（都在 D:\Live2D 下跑）：

    1) 生成手动激活文件（备用方案，Hub 登录不了时用）
         powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\activate-license.ps1 -GenerateAlf
       产出 D:\Live2D\Unity_v6000.0.30f1.alf，
       拿到 https://license.unity3d.com/manual 上传（需登录），换回 .ulf 文件。

    2) 导入 .ulf 激活
         powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\activate-license.ps1 -Ulf D:\Live2D\Unity_v6000.0.30f1.ulf

    首选方案仍然是 Unity Hub 登录拿 Personal license（Hub → Licenses → Add license），
    成功后 %PROGRAMDATA%\Unity\ 下会出现 Unity_lic.ulf。
#>
param(
    [string]$Ulf,
    [switch]$GenerateAlf,
    [string]$Editor = "D:\Unity\6000.0.30f1\Editor\Unity.exe"
)

$ErrorActionPreference = "Stop"
if (-not (Test-Path $Editor)) { throw "找不到编辑器：$Editor" }

$logDir = "D:\Live2D\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

if ($GenerateAlf) {
    $log = Join-Path $logDir "alf.log"
    & $Editor -batchmode -quit -nographics -createManualActivationFile -logFile $log | Out-Null
    $alf = Get-ChildItem "D:\Live2D" -Filter "*.alf" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($alf) {
        Write-Host "已生成：$($alf.FullName)" -ForegroundColor Green
        Write-Host "下一步：打开 https://license.unity3d.com/manual 登录并上传该文件，下载 .ulf 后再执行："
        Write-Host "  powershell -ExecutionPolicy Bypass -File $PSCommandPath -Ulf <你的.ulf>"
    } else {
        Write-Host "没有生成 .alf，见 $log" -ForegroundColor Red
    }
    exit 0
}

if ($Ulf) {
    if (-not (Test-Path $Ulf)) { throw "找不到 .ulf：$Ulf" }
    $log = Join-Path $logDir "activate.log"
    & $Editor -batchmode -quit -nographics -manualLicenseFile $Ulf -logFile $log | Out-Null
    Write-Host "已执行导入，检查 %PROGRAMDATA%\Unity\Unity_lic.ulf 是否出现：" -ForegroundColor Cyan
    if (Test-Path "$env:PROGRAMDATA\Unity\Unity_lic.ulf") { Write-Host "激活成功" -ForegroundColor Green }
    else { Write-Host "未检测到许可证，见 $log" -ForegroundColor Yellow }
    exit 0
}

Write-Host "用法：-GenerateAlf  或  -Ulf <path.ulf>" -ForegroundColor Yellow
exit 1

