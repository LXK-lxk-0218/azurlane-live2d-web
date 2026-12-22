@echo off
chcp 65001 >nul
rem 停止后台运行的网页服务（只结束占用 8080 的 python 进程）
setlocal
set "PORT=8080"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='SilentlyContinue'; $port=%PORT%; $conns=Get-NetTCPConnection -State Listen -LocalPort $port; if(-not $conns){ Write-Host '网页服务未运行'; exit 1 }; $stopped=$false; foreach($conn in ($conns | Sort-Object OwningProcess -Unique)){ $proc=Get-Process -Id $conn.OwningProcess; if($proc -and $proc.ProcessName -like 'python*'){ Stop-Process -Id $proc.Id -Force; Write-Host ('已停止网页服务，PID ' + $proc.Id); $stopped=$true } }; if(-not $stopped){ Write-Host '8080 端口被其他程序占用，未结束：' ; $conns | ForEach-Object { $p=Get-Process -Id $_.OwningProcess; Write-Host ('  PID ' + $_.OwningProcess + ' ' + $p.ProcessName) }; exit 1 }; exit 0"

if errorlevel 1 (
  echo.
  pause
  exit /b 1
)

ping -n 3 127.0.0.1 >nul
exit /b 0
