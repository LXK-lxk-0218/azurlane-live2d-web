@echo off
rem 启动网页版（静态服务 + 素材一键更新接口）
rem 页面：/web/site/   接口：POST /api/update
rem 服务根目录自动取本文件所在目录的上一级，克隆到任何位置都能用
setlocal

set "WEB_DIR=%~dp0"
set "ROOT=%WEB_DIR%.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
set "PORT=8080"
set "URL=http://127.0.0.1:%PORT%/web/site/"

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

echo 服务根目录：%ROOT%
echo 打开地址：  %URL%
echo 关闭此窗口即停止服务。
echo.

start "" "%URL%"
python "%WEB_DIR%serve.py" %PORT%
