<#
    一键下载素材（模型 / 语音）

    用法（在仓库根目录）：
        powershell -ExecutionPolicy Bypass -File setup-assets.ps1            # 全量：271 套模型 + 全部语音（约 7~8 GB）
        powershell -ExecutionPolicy Bypass -File setup-assets.ps1 -Sample 3  # 只下 3 套模型，不下载语音（约 300 MB）
        powershell -ExecutionPolicy Bypass -File setup-assets.ps1 -SkipVoices
        powershell -ExecutionPolicy Bypass -File setup-assets.ps1 -DryRun    # 只打印计划，不实际下载

    说明：
      * 素材来自第三方公开仓库 / 数据集，本脚本只是下载与整理，不托管任何素材；
      * 需要 git（含 git-lfs）、Python 3.9+；
      * 已经存在的文件会跳过，可重复执行。
#>
param(
    [int]$Sample = 0,
    [switch]$SkipVoices,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$ModelRepo = Join-Path $Root "AzurLaneLive2D"
$VoiceDir = Join-Path $Root "VoicesByAction"
$IndexDb = Join-Path $Root "voice-tools\index.sqlite3"
$Manifest = Join-Path $Root "skins.manifest.json"

function Step($text) { Write-Host "`n=== $text ===" -ForegroundColor Cyan }
function Ok($text)   { Write-Host "    [OK] $text" -ForegroundColor Green }
function Warn($text) { Write-Host "    [!]  $text" -ForegroundColor Yellow }
function Info($text) { Write-Host "         $text" -ForegroundColor DarkGray }

function Have($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }

# ---------- 0. 环境检查 ----------
Step "0/5 环境检查"
if (-not (Have "git")) { throw "未找到 git，请先安装：https://git-scm.com/download/win" }
Ok ("git " + ((git --version) -replace 'git version ', ''))
$lfs = $null
try { $lfs = git lfs version 2>$null } catch { }
if (-not $lfs) {
    Warn "未检测到 git-lfs，模型主体无法下载"
    Info "安装：winget install --id GitHub.GitLFS  或访问 https://git-lfs.com/"
    if (-not $DryRun) { throw "请先安装 git-lfs 后重试" }
} else {
    Ok ("git-lfs " + ($lfs -replace 'git-lfs/', ''))
}
$python = if (Have "python") { "python" } elseif (Have "py") { "py" } else { $null }
if (-not $python) { throw "未找到 Python，请安装 Python 3.9+ 并勾选 Add to PATH" }
Ok ("Python " + (& $python --version 2>&1))

# ---------- 1. 拉取模型仓库（不含 LFS 实体）----------
Step "1/5 模型仓库"
$runGit = { param([string[]]$args_) if ($DryRun) { Info ("[dry] git " + ($args_ -join ' ')) } else { & git @args_ } }

if (Test-Path (Join-Path $ModelRepo ".git")) {
    Ok "已存在，尝试更新"
    & $runGit @("-C", $ModelRepo, "pull", "--ff-only")
} else {
    Info "克隆 bungaku-moe/AzurLaneLive2D（约 172 MB，不含模型实体）"
    & $runGit @("clone", "--depth", "1", "https://github.com/bungaku-moe/AzurLaneLive2D.git", $ModelRepo)
}

# ---------- 2. 下载模型实体（LFS）----------
Step "2/5 模型文件（Git LFS）"
if ($Sample -gt 0) {
    $assets = @()
    if (Test-Path $Manifest) {
        $manifestData = Get-Content $Manifest -Raw -Encoding utf8 | ConvertFrom-Json
        $assets = $manifestData.skins | Select-Object -First $Sample -ExpandProperty asset
    }
    if ($assets.Count -eq 0) { throw "无法从 skins.manifest.json 读取资源名" }
    $includes = ($assets | ForEach-Object { "Live2D/$_/*" }) -join ","
    Info ("只下载 " + $assets.Count + " 套：" + ($assets -join ", "))
} else {
    $includes = "Live2D/*/*.moc3,Live2D/*/textures/*.png,Live2D/*/*.physics3.json,Live2D/*/motions/*"
    Info "全量下载（约 6~7 GB，视网络可能需要 30 分钟以上）"
}

if ($DryRun) {
    Info ("[dry] git -C AzurLaneLive2D lfs pull --include=`"$includes`"")
} else {
    & git -C $ModelRepo lfs pull "--include=$includes"
}

# ---------- 3. 语音索引 ----------
$needVoices = (-not $SkipVoices) -and ($Sample -eq 0)
Step "3/5 语音" + $(if ($needVoices) { "" } else { "（跳过）" })
if (-not $needVoices) {
    Info "已跳过（-SkipVoices 或 -Sample 模式）"
} elseif (Test-Path $IndexDb) {
    Ok "索引已存在，跳过下载"
} else {
    Info "下载语音索引 index.sqlite3（约 155 MB）"
    if ($DryRun) {
        Info "[dry] curl index.sqlite3"
    } else {
        curl.exe -L --progress-bar -o $IndexDb "https://huggingface.co/datasets/Moear/AzurLane-Voice-20261118/resolve/main/index.sqlite3"
        if ($LASTEXITCODE -ne 0) { throw "索引下载失败，可稍后重试或手动下载" }
    }
}

# ---------- 4. 抓取并整理语音 ----------
Step "4/5 语音抓取与整理"
if (-not $needVoices) {
    Info "已跳过"
} elseif ($DryRun) {
    Info "[dry] fetch_many.py / verify_voices.py / rename_by_action.py"
} else {
    Push-Location (Join-Path $Root "voice-tools")
    try {
        & $python "fetch_many.py" "6"
        & $python "verify_voices.py" "--fix"
        & $python "rename_by_action.py"
    } finally {
        Pop-Location
    }
}

# ---------- 5. 完成 ----------
Step "5/5 完成"
if ($DryRun) {
    Write-Host "`n这是演练（-DryRun），没有下载任何文件。" -ForegroundColor Yellow
} else {
    $modelCount = 0
    if (Test-Path $ModelRepo) {
        $modelCount = (Get-ChildItem (Join-Path $ModelRepo "Live2D") -Directory -ErrorAction SilentlyContinue | Where-Object {
            Test-Path (Join-Path $_.FullName ($_.Name + ".moc3"))
        }).Count
    }
    $voiceCount = 0
    if (Test-Path $VoiceDir) {
        $voiceCount = (Get-ChildItem $VoiceDir -Recurse -File -Filter *.ogg | Measure-Object).Count
    }
    Ok ("可用模型 $modelCount 套；语音文件 $voiceCount 个")
}

Write-Host @"

下一步：
    双击 web\启动网页版.bat
    浏览器打开 http://127.0.0.1:8080/web/site/

补充：
    * 只下了部分模型时，列表里其余皮肤点开会是黑屏（文件不存在），属正常；
    * 想补全其余素材，再跑一次本脚本（不带 -Sample）即可；
    * 素材更新请用网页抽屉里的「更新素材」按钮（需 serve.py 启动）。
"@ -ForegroundColor Gray
