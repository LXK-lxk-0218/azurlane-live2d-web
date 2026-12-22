<#
    把 D:\Live2D\Azure-Gravure 的 ProjectVersion.txt 改成指定的编辑器版本。

    用途：工程原本声明 6000.0.48f1，而本机装的是 6000.0.30f1（国内 CDN 只有这个）。
    直接打开时 Unity 会弹「项目由更新版本保存」的提示；点 Continue 可以继续。
    如果不想看到这个提示，用本脚本把版本号改成实际用的编辑器。

    用法：
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\set-project-version.ps1 6000.0.30f1 62b05ba0686a
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\set-project-version.ps1          # 读已装编辑器版本
        powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\set-project-version.ps1 -Restore # 恢复 git 里的原值

    注意：这个文件由 git 跟踪，回滚用 git checkout -- ProjectSettings/ProjectVersion.txt
#>
param(
    [string]$Version,
    [string]$Revision,
    [switch]$Restore
)

$ErrorActionPreference = "Stop"
$project = "D:\Live2D\Azure-Gravure"
$file = Join-Path $project "ProjectSettings\ProjectVersion.txt"

if ($Restore) {
    & git -C $project checkout -- "ProjectSettings/ProjectVersion.txt"
    Write-Host "已恢复 git 中的原值：" -NoNewline
    Get-Content $file | Select-Object -First 1
    exit 0
}

if (-not $Version) {
    $candidates = Get-ChildItem "D:\Unity" -Directory -ErrorAction SilentlyContinue |
        Where-Object { Test-Path (Join-Path $_.FullName "Editor\Unity.exe") } |
        Sort-Object Name -Descending
    if (-not $candidates) { throw "D:\Unity 下没有找到编辑器" }
    $Version = $candidates[0].Name
    Write-Host "使用已装编辑器：$Version"
}

# 从编辑器自身的 Unity.exe 版本信息里取 changeset（ProductVersion 形如 6000.0.30f1_62b05ba0686a）
if (-not $Revision) {
    $exe = "D:\Unity\$Version\Editor\Unity.exe"
    if (Test-Path $exe) {
        $pv = (Get-Item $exe).VersionInfo.ProductVersion
        if ($pv -match '_(?<rev>[0-9a-f]{12})') { $Revision = $Matches['rev'] }
    }
}
if (-not $Revision) { throw "无法确定 changeset，请显式传入第二个参数" }

$content = "m_EditorVersion: $Version`r`nm_EditorVersionWithRevision: $Version ($Revision)`r`n"
Set-Content -Path $file -Value $content -NoNewline -Encoding ascii
Write-Host "已写入 $file :"
Get-Content $file
Write-Host ""
Write-Host "回滚：git -C $project checkout -- ProjectSettings/ProjectVersion.txt"

