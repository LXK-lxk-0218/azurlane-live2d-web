@echo off
chcp 65001 >nul
rem 一键下载素材（模型 + 语音）
rem 全量约 7-8 GB；只想先试几套请用命令行加 -Sample 3
setlocal
set "DIR=%~dp0"

where powershell >nul 2>nul
if errorlevel 1 (
  echo [!] 未找到 powershell
  pause
  exit /b 1
)

echo.
echo  即将下载 Live2D 素材（模型约 6-7 GB，语音约 0.5 GB）
echo  素材来自第三方公开仓库，本项目不托管任何素材。
echo  已存在的文件会自动跳过，可随时中断、之后重跑续传。
echo.
choice /c YN /m "继续吗"
if errorlevel 2 exit /b 0

powershell -NoProfile -ExecutionPolicy Bypass -File "%DIR%setup-assets.ps1"
echo.
pause
