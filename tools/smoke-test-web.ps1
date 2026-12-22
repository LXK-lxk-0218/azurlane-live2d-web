<#
    网页版冒烟测试：构建 → 部署 → 起服务 → 逐项校验
    用法： powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\smoke-test-web.ps1
    退出码 0 = 全部通过
#>
param(
    [int]$Port = 8080,
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"
$Root = "D:\Live2D"
$Demo = "$Root\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
$Site = "$Root\web\site"
$Base = "http://127.0.0.1:$Port"

$script:failed = 0
$script:passed = 0

function Check($name, [bool]$ok, $detail = "") {
    if ($ok) {
        $script:passed++
        Write-Host ("[PASS] {0,-42} {1}" -f $name, $detail) -ForegroundColor Green
    } else {
        $script:failed++
        Write-Host ("[FAIL] {0,-42} {1}" -f $name, $detail) -ForegroundColor Red
    }
}

function HttpCode($path) {
    $code = curl.exe -s -o NUL -w "%{http_code}" --max-time 15 "$Base$path" 2>$null
    return [string]$code
}

Write-Host "=== 1. SDK 补丁锚点 ===" -ForegroundColor Cyan
$motionFile = "$Root\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Framework\src\motion\cubismmotion.ts"
$hasPartOpacityFix = (Select-String -Path $motionFile -Pattern "partOpacityIndex" -Quiet) -eq $true
Check "PartOpacity 补丁已应用" $hasPartOpacityFix "cubismmotion.ts"

Write-Host "`n=== 2. 构建与部署 ===" -ForegroundColor Cyan
if (-not $SkipBuild) {
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    Push-Location $Demo
    try {
        $output = & npm run build 2>&1
        $buildOk = $LASTEXITCODE -eq 0
    } finally {
        Pop-Location
        $ErrorActionPreference = $prevEap
    }
    Check "npm run build" $buildOk ($output | Select-Object -Last 1)

    if ($buildOk) {
        if (Test-Path $Site) { Remove-Item $Site -Recurse -Force }
        New-Item -ItemType Directory -Force -Path $Site | Out-Null
        Copy-Item "$Demo\dist\*" $Site -Recurse -Force
        Remove-Item "$Site\Resources" -Recurse -Force -ErrorAction SilentlyContinue
        if (-not (Test-Path "$Site\bgm\bgm.ogg") -and (Test-Path "$Demo\public\bgm\bgm.ogg")) {
            New-Item -ItemType Directory -Force -Path "$Site\bgm" | Out-Null
            Copy-Item "$Demo\public\bgm\bgm.ogg" "$Site\bgm\bgm.ogg" -Force
        }
        Check "站点部署" (Test-Path "$Site\index.html") ((Get-ChildItem $Site -Recurse -File | Measure-Object Length -Sum).Sum / 1MB).ToString("N1") + " MB"
    }
} else {
    Write-Host "（跳过构建，使用现有站点）" -ForegroundColor DarkGray
}

Write-Host "`n=== 3. 服务 ===" -ForegroundColor Cyan
$listening = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
if (-not $listening) {
    Write-Host "服务未运行，启动 serve.py ..." -ForegroundColor Yellow
    Start-Process -FilePath "python" -ArgumentList @("$Root\web\serve.py", "$Port") -WorkingDirectory $Root -WindowStyle Hidden
    Start-Sleep -Seconds 3
    $listening = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
}
Check "8080 端口监听" ([bool]$listening)

Write-Host "`n=== 4. HTTP 可达性 ===" -ForegroundColor Cyan
$httpTargets = @(
    @{ Path = "/web/site/"; Name = "站点首页" },
    @{ Path = "/skins.manifest.json"; Name = "皮肤清单" },
    @{ Path = "/voice-texts.json"; Name = "台词库" },
    @{ Path = "/api/ping"; Name = "更新接口" },
    @{ Path = "/web/site/bgm/bgm.ogg"; Name = "BGM" },
    @{ Path = "/AzurLaneLive2D/Live2D/bisimai_2/bisimai_2.model3.json"; Name = "样例 model3.json" },
    @{ Path = "/AzurLaneLive2D/Live2D/bisimai_2/bisimai_2.moc3"; Name = "样例 moc3" },
    @{ Path = "/AzurLaneLive2D/Live2D/bisimai_2/textures/texture_00.png"; Name = "样例贴图" },
    @{ Path = "/VoicesByAction/bisimai_2/login.ogg"; Name = "样例语音" }
)
foreach ($t in $httpTargets) {
    Check $t.Name ((HttpCode $t.Path) -eq "200") $t.Path
}

Write-Host "`n=== 5. 数据校验 ===" -ForegroundColor Cyan
try {
    $manifest = curl.exe -s --max-time 20 "$Base/skins.manifest.json" | ConvertFrom-Json
    $skins = $manifest.skins
    Check "皮肤数量 = 271" ($skins.Count -eq 271) "实际 $($skins.Count)"

    $noZh = @($skins | Where-Object { -not $_.shipZh }).Count
    Check "全部有中文角色名" ($noZh -eq 0) "缺失 $noZh"

    $noVoice = @($skins | Where-Object { -not $_.voiceFiles -or $_.voiceFiles.Count -eq 0 }).Count
    Check "全部有语音列表" ($noVoice -eq 0) "缺失 $noVoice"

    $dupIds = $skins | Group-Object skinId | Where-Object {
        $_.Count -gt 1 -and (($_.Group | ForEach-Object { $_.asset -replace '_hx$', '' } | Sort-Object -Unique).Count -gt 1)
    }
    Check "无重复 skin_id" ($dupIds.Count -eq 0) "重复 $($dupIds.Count) 组"

    $missingDir = @($skins | Where-Object { -not (Test-Path "$Root\AzurLaneLive2D\Live2D\$($_.asset)") }).Count
    Check "模型目录齐全" ($missingDir -eq 0) "缺失 $missingDir"
} catch {
    Check "manifest 解析" $false $_.Exception.Message
}

Write-Host "`n=== 6. 前端产物标记 ===" -ForegroundColor Cyan
$bundle = Get-ChildItem "$Site\assets\*.js" | Sort-Object Length -Descending | Select-Object -First 1
$bundleText = Get-Content $bundle.FullName -Raw

$mustHave = @(
    "azuregravure:voice", "azuregravure.voiceBindings.v1", "zh-names", "update-btn",
    "gyro-btn", "part-feedback", "follow-drag", "/bgm/bgm.", "getPartIndex"
)
foreach ($marker in $mustHave) {
    Check "bundle 含 $marker" ($bundleText.Contains($marker))
}
$mustNotHave = @("hotzone-layer", "debugparts", "__agNoFix", "__agPlain", "debugLogArmParts")
foreach ($marker in $mustNotHave) {
    Check "bundle 不含 $marker" (-not $bundleText.Contains($marker))
}

Write-Host ""
Write-Host ("结果：通过 {0} 项，失败 {1} 项" -f $script:passed, $script:failed) -ForegroundColor $(if ($script:failed -eq 0) { "Green" } else { "Red" })
if ($script:failed -eq 0) {
    Write-Host "冒烟测试全部通过： $Base/web/site/" -ForegroundColor Green
    exit 0
} else {
    exit 1
}
