<#
    重新构建并部署网页版（改代码 / 换素材 / 重新生成清单之后跑）

    用法：
        powershell -ExecutionPolicy Bypass -File D:\Live2D\web\rebuild.ps1
#>
param(
    [string]$Demo = "D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo",
    [string]$Site = "D:\Live2D\web\site"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $Demo)) { throw "找不到 Demo 目录：$Demo" }

Write-Host "[1/4] 构建（tsc + vite）..." -ForegroundColor Cyan
Push-Location $Demo
try {
    npm run build | Select-Object -Last 6 | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "构建失败（exit $LASTEXITCODE）" }
} finally {
    Pop-Location
}

Write-Host "[2/4] 复制到站点目录..." -ForegroundColor Cyan
if (Test-Path $Site) { Remove-Item $Site -Recurse -Force }
New-Item -ItemType Directory -Force -Path $Site | Out-Null
Copy-Item "$Demo\dist\*" $Site -Recurse -Force
Remove-Item "$Site\Resources" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "[3/4] 保证 BGM 还在..." -ForegroundColor Cyan
if (-not (Test-Path "$Site\bgm\bgm.ogg")) {
    if (Test-Path "$Demo\public\bgm\bgm.ogg") {
        New-Item -ItemType Directory -Force -Path "$Site\bgm" | Out-Null
        Copy-Item "$Demo\public\bgm\bgm.ogg" "$Site\bgm\bgm.ogg" -Force
        Write-Host "      已从 public 恢复 bgm.ogg"
    } else {
        Write-Host "      未找到 bgm.ogg（可选）" -ForegroundColor Yellow
    }
}

Write-Host "[4/4] 检查产物..." -ForegroundColor Cyan
$bundle = (Select-String -Path "$Site\index.html" -Pattern 'assets/index-[^"]+\.js').Matches.Value
$size = (Get-ChildItem $Site -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
Write-Host "      bundle : $bundle"
Write-Host "      站点   : $([math]::Round($size,2)) MB"
Write-Host ""

$port = Get-NetTCPConnection -State Listen -LocalPort 8080 -ErrorAction SilentlyContinue
if ($port) {
    Write-Host "服务在跑，直接刷新浏览器（Ctrl+F5）：http://127.0.0.1:8080/web/site/" -ForegroundColor Green
} else {
    Write-Host "服务未启动，双击 D:\Live2D\web\启动网页版.bat" -ForegroundColor Yellow
}
