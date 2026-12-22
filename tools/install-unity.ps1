<#
    安装 Unity 6000.0.48f1 到 D:\Unity\6000.0.48f1（免 UAC、不注册 Hub）

    为什么要用这个脚本：本机网络会把 download.unity3d.com 302 到国内 CDN
    （download.unitychina.cn），而国内 CDN 没有 6000.x 的安装包，直接跑
    `unity install` 会返回 404。开启代理后再跑本脚本即可。

    用法：
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\install-unity.ps1
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\install-unity.ps1 -Proxy http://127.0.0.1:7890
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\install-unity.ps1 -Version 6000.0.48f1 -Dir D:\Unity\6000.0.48f1

    说明：
      - 不传 -Proxy 时会自动探测 7890 / 7897 / 10809 / 1080 / 8080。
      - 探测到代理就先验证下载地址是否真的可下载（HTTP 200），再交给 Unity CLI。
      - 装完不会注册到 Hub；用 打开工程.bat 或直接调用 Unity.exe 打开工程。
#>
param(
    [string]$Version = "6000.0.48f1",
    [string]$Dir = "D:\Unity\6000.0.48f1",
    [string]$Proxy,
    [string]$Changeset = "170d2541580d",
    [switch]$NoProxy
)

$ErrorActionPreference = "Stop"
$cli = Join-Path $env:LOCALAPPDATA "Microsoft\WindowsApps\unity.exe"
$url = "https://download.unity3d.com/download_unity/$Changeset/Windows64EditorInstaller/UnitySetup64-$Version.exe"

if (-not (Test-Path $cli)) {
    Write-Host "[1/3] 未检测到 Unity CLI，正在用 winget 安装 ..." -ForegroundColor Cyan
    winget install --id Unity.CLI -e --accept-package-agreements --accept-source-agreements --silent | Out-Host
}
if (-not (Test-Path $cli)) { throw "Unity CLI 安装失败：$cli 不存在" }

function Test-Download([string]$proxyUrl) {
    $curlArgs = @("-s", "-o", "NUL", "-w", "%{http_code}", "--max-time", "25", "-L")
    if ($proxyUrl) { $curlArgs += @("-x", $proxyUrl) }
    $curlArgs += $url
    $code = & curl.exe @curlArgs
    return $code
}

$candidates = @()
if ($NoProxy) {
    $candidates += @{ Name = "直连"; Url = $null }
} elseif ($Proxy) {
    $candidates += @{ Name = "指定代理 $Proxy"; Url = $Proxy }
} else {
    foreach ($port in 7890, 7897, 10809, 1080, 8080) {
        $open = Test-NetConnection -ComputerName 127.0.0.1 -Port $port -InformationLevel Quiet -WarningAction SilentlyContinue
        if ($open) { $candidates += @{ Name = "本地代理 127.0.0.1:$port"; Url = "http://127.0.0.1:$port" } }
    }
    $candidates += @{ Name = "直连"; Url = $null }
}

$chosen = $null
foreach ($c in $candidates) {
    Write-Host "[2/3] 测试 $($c.Name) 能否下载安装包 ..." -ForegroundColor Cyan
    $code = Test-Download $c.Url
    Write-Host "      HTTP $code"
    if ($code -eq "200") { $chosen = $c; break }
}

if (-not $chosen) {
    Write-Host ""
    Write-Host "所有通道都拿不到安装包（返回 404/000）。" -ForegroundColor Red
    Write-Host "原因是国内 CDN 没有 $Version，需要先开代理/VPN 再重跑本脚本，" -ForegroundColor Yellow
    Write-Host "或手动下载安装包后放到 $Dir 并自行解压。" -ForegroundColor Yellow
    Write-Host "下载地址：$url"
    exit 1
}

Write-Host "[2/3] 使用通道：$($chosen.Name)" -ForegroundColor Green
if ($chosen.Url) {
    $env:HTTP_PROXY = $chosen.Url
    $env:HTTPS_PROXY = $chosen.Url
}

New-Item -ItemType Directory -Force -Path (Split-Path $Dir -Parent) | Out-Null
Write-Host "[3/3] 开始安装 $Version -> $Dir（约 3.8 GB，需要几分钟）..." -ForegroundColor Cyan
& $cli install $Version -a x86_64 -y --accept-eula --no-elevate -d $Dir
$code = $LASTEXITCODE

if (Test-Path (Join-Path $Dir "Editor\Unity.exe")) {
    Write-Host ""
    Write-Host "安装成功：$(Join-Path $Dir 'Editor\Unity.exe')" -ForegroundColor Green
    Write-Host "下一步：双击 D:\Live2D\tools\打开工程.bat，或在 Hub 里 Add project 选 D:\Live2D\Azure-Gravure" -ForegroundColor Green
    exit 0
}

Write-Host "安装失败（exit $code）。可加 -Proxy 指定代理，例如 -Proxy http://127.0.0.1:7890" -ForegroundColor Red
exit $code


