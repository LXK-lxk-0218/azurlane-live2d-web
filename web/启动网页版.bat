@echo off
rem 启动网页版（静态服务 + 素材一键更新接口）
rem 页面：/web/site/   接口：POST /api/update
setlocal

set ROOT=D:\Live2D
set PORT=8080
set URL=http://127.0.0.1:%PORT%/web/site/

where python >nul 2>nul
if errorlevel 1 (
  echo [!] 没找到 python，无法启动本地服务器。
  pause
  exit /b 1
)

echo 服务根目录：%ROOT%
echo 打开地址：  %URL%
echo 关闭此窗口即停止服务。
echo.

start "" "%URL%"
python "%ROOT%\web\serve.py" %PORT%
