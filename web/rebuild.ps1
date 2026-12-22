<#
    重新构建并部署网页版（改代码 / 换素材 / 重新生成清单之后跑）

    所有路径默认以本脚本所在目录为基准，克隆到任意位置都能直接跑。

    用法：
        powershell -ExecutionPolicy Bypass -File web\rebuild.ps1
        powershell -ExecutionPolicy Bypass -File web\rebuild.ps1 -Demo "D:\其他位置\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
#>
param(
    [string]$Demo = "",
    [string]$Site = ""
)

$ErrorActionPreference = "Stop"

$WebDir = $PSScriptRoot
$RootDir = Split-Path -Parent $WebDir
if (-not $Demo) {
    $Demo = Join-Path $WebDir "_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
}
if (-not $Site) {
    $Site = Join-Path $WebDir "site"
}

if (-not (Test-Path $Demo)) {
    Write-Host "找不到 Cubism Demo 目录：$Demo" -ForegroundColor Yellow
    Write-Host "  如果你只需要运行，请使用仓库自带的 web\site（无需构建）。" -ForegroundColor Yellow
    Write-Host "  如需构建，请参考《下载与使用.md》第四节安装 Cubism SDK for Web 5-r.3。" -ForegroundColor Yellow
    exit 1
}

Write-Host "[1/4] 构建（tsc + vite）..." -ForegroundColor Cyan
$prevEap = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
Push-Location $Demo
try {
    $output = & npm run build 2>&1
    $buildOk = $LASTEXITCODE -eq 0
    $output | Select-Object -Last 6 | Out-Host
    if (-not $buildOk) { throw "构建失败（exit $LASTEXITCODE）" }
} finally {
    Pop-Location
    $ErrorActionPreference = $prevEap
}

Write-Host "[2/4] 复制到站点目录..." -ForegroundColor Cyan
if (Test-Path $Site) { Remove-Item $Site -Recurse -Force }
New-Item -ItemType Directory -Force -Path $Site | Out-Null
Copy-Item "$Demo\dist\*" $Site -Recurse -Force
Remove-Item "$Site\Resources" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "[3/4] 保证 BGM 还在..." -ForegroundColor Cyan
$bgmSrc = Join-Path $Demo "public\bgm\bgm.ogg"
$bgmDst = Join-Path $Site "bgm\bgm.ogg"
if (-not (Test-Path $bgmDst)) {
    if (Test-Path $bgmSrc) {
        New-Item -ItemType Directory -Force -Path (Join-Path $Site "bgm") | Out-Null
        Copy-Item $bgmSrc $bgmDst -Force
        Write-Host "      已从 public 恢复 bgm.ogg"
    } else {
        Write-Host "      未找到 bgm.ogg（可选）" -ForegroundColor Yellow
    }
}

Write-Host "[4/4] 检查产物..." -ForegroundColor Cyan
$bundle = (Select-String -Path (Join-Path $Site "index.html") -Pattern 'assets/index-[^"]+\.js').Matches.Value
$size = (Get-ChildItem $Site -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
Write-Host "      bundle : $bundle"
Write-Host "      站点   : $([math]::Round($size, 2)) MB"
Write-Host ""

$port = Get-NetTCPConnection -State Listen -LocalPort 8080 -ErrorAction SilentlyContinue
if ($port) {
    Write-Host "服务在跑，直接刷新浏览器（Ctrl+F5）：http://127.0.0.1:8080/web/site/" -ForegroundColor Green
} else {
    Write-Host ("服务未启动，双击 {0}\web\启动网页版.bat" -f $RootDir) -ForegroundColor Yellow
}
