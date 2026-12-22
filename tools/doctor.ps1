<#
    环境体检：网页版为主，Unity 版仅在装了编辑器时才检查。

    用法：powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\doctor.ps1
#>
$ErrorActionPreference = "Continue"
$ok = 0; $bad = 0

function Check($name, $passed, $detail) {
    if ($passed) {
        Write-Host ("[PASS] {0,-26} {1}" -f $name, $detail) -ForegroundColor Green
        $script:ok++
    } else {
        Write-Host ("[FAIL] {0,-26} {1}" -f $name, $detail) -ForegroundColor Red
        $script:bad++
    }
}

function Info($name, $detail) {
    Write-Host ("[INFO] {0,-26} {1}" -f $name, $detail) -ForegroundColor DarkYellow
}

Write-Host "=== Live2D 工作区体检 ===" -ForegroundColor Cyan
Write-Host ""

# ---------- 网页版 ----------
Check "网页站点" (Test-Path "D:\Live2D\web\site\index.html") "D:\Live2D\web\site"
$port = Get-NetTCPConnection -State Listen -LocalPort 8080 -ErrorAction SilentlyContinue
Check "本地服务器 8080" ($null -ne $port) $(if ($port) { "运行中 http://127.0.0.1:8080/web/site/" } else { "未启动：双击 web\启动网页版.bat" })
Check "皮肤索引" (Test-Path "D:\Live2D\skins.manifest.json") ("{0:N0} KB" -f ((Get-Item "D:\Live2D\skins.manifest.json" -ErrorAction SilentlyContinue).Length / 1KB))

$skins = (Get-ChildItem "D:\Live2D\AzurLaneLive2D\Live2D" -Directory -ErrorAction SilentlyContinue | Measure-Object).Count
Check "模型套数" ($skins -eq 271) "$skins 套"
$voices = (Get-ChildItem "D:\Live2D\VoicesByAction" -Directory -ErrorAction SilentlyContinue | Measure-Object).Count
Check "语音套数（动作名）" ($voices -eq 271) "$voices 套"
Check "默认模型" (Test-Path "D:\Live2D\AzurLaneLive2D\Live2D\bisimai_2\bisimai_2.model3.json") "bisimai_2.model3.json"

# ---------- 数据 / 工具 ----------
Check "三个数据库 JSON" (Test-Path "D:\Live2D\data\ship_skin_list.json") "D:\Live2D\data（网页版可不依赖）"
Check "语音工具" (Test-Path "D:\Live2D\voice-tools\fetch_voice.py") "voice-tools"
Check "Cubism Web SDK" (Test-Path "D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Core\live2dcubismcore.js") "5-r.3（重建网页版用）"
Check "Unity 工程归档" (Test-Path "D:\Live2D\tools\archive\AzureGravure-reference\Scripts") "archive\AzureGravure-reference"
Check "工程补丁" (Test-Path "D:\Live2D\工程补丁.patch") ("{0:N0} B" -f ((Get-Item "D:\Live2D\工程补丁.patch" -ErrorAction SilentlyContinue).Length))

$free = [math]::Round((Get-PSDrive D).Free / 1GB, 1)
Check "D 盘剩余空间" ($free -gt 10) "$free GB"

# ---------- Unity（可选） ----------
Write-Host ""
$editors = Get-ChildItem "D:\Unity" -Directory -ErrorAction SilentlyContinue |
    Where-Object { Test-Path (Join-Path $_.FullName "Editor\Unity.exe") }
if ($editors) {
    $versions = ($editors | ForEach-Object { $_.Name }) -join ", "
    Info "Unity 编辑器" $versions
    $ulf = Test-Path "$env:PROGRAMDATA\Unity\Unity_lic.ulf"
    $ent = Test-Path "$env:LOCALAPPDATA\Unity\licenses\UnityEntitlementLicense.xml"
    Info "Unity license" $(if ($ent) { "entitlement" } elseif ($ulf) { "ULF" } else { "未激活" })
    Info "Unity 工程" $(if (Test-Path "D:\Live2D\Azure-Gravure") { "存在" } else { "已删除（可用 tools\install-unity.ps1 + git clone 恢复）" })
} else {
    Info "Unity 编辑器" "未安装（当前只用网页版）"
    Info "Unity 工程" $(if (Test-Path "D:\Live2D\Azure-Gravure") { "存在" } else { "已删除" })
}

Write-Host ""
Write-Host "通过 $ok 项，失败 $bad 项" -ForegroundColor $(if ($bad -eq 0) { "Green" } else { "Yellow" })
if ($bad -gt 0) {
    Write-Host ""
    Write-Host "常见修复：" -ForegroundColor Cyan
    Write-Host "  服务器没起来 -> 双击 D:\Live2D\web\启动网页版.bat"
    Write-Host "  页面打不开   -> 确认服务根目录是 D:\Live2D，且端口 8080 未被占用"
} else {
    Write-Host "一切就绪：http://127.0.0.1:8080/web/site/" -ForegroundColor Green
}
