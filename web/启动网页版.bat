@echo off
chcp 65001 >nul
rem 启动网页版：后台运行，cmd 窗口自动关闭
rem 页面：/web/site/   接口：POST /api/update
rem 停止服务：双击 停止网页版.bat
setlocal

set "WEB_DIR=%~dp0"
set "ROOT=%WEB_DIR%.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
set "PORT=8080"
set "URL=http://127.0.0.1:%PORT%/web/site/"
set "LOG=%ROOT%\logs\serve.log"

where python >nul 2>nul
if errorlevel 1 (
  echo [!] 没找到 python，无法启动本地服务器。
  echo     请先安装 Python 3.9+ 并勾选 "Add python.exe to PATH"。
  pause
  exit /b 1
)

if not exist "%ROOT%\web\site\index.html" (
  echo [!] 没找到 web\site（构建产物）。
  echo     请确认仓库完整，或运行：powershell -File "%ROOT%\web\rebuild.ps1"
  pause
  exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='SilentlyContinue'; $port=%PORT%; $listen=Get-NetTCPConnection -State Listen -LocalPort $port; if($listen){ exit 0 }; $log='%LOG%'; New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null; Start-Process -FilePath 'python' -ArgumentList @('-u', '%WEB_DIR%serve.py', [string]$port) -WorkingDirectory '%ROOT%' -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError ($log + '.err') | Out-Null; for($i=0; $i -lt 40; $i++){ try { Invoke-WebRequest -UseBasicParsing ('http://127.0.0.1:' + $port + '/api/ping') -TimeoutSec 1 | Out-Null; exit 0 } catch { Start-Sleep -Milliseconds 250 } }; exit 1"

if errorlevel 1 (
  echo [!] 服务启动失败，请查看日志：
  echo     %LOG%
  echo     %LOG%.err
  pause
  exit /b 1
)

start "" "%URL%"
exit /b 0
