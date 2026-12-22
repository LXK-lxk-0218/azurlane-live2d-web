@echo off
rem Open the Azure-Gravure project with an installed Unity editor.
rem Order: exact project version first, then newer 6.0 patches, then the CN-mirror build.
setlocal

set PROJECT=D:\Live2D\Azure-Gravure
set UNITY_EXE=

if exist "D:\Unity\6000.0.48f1\Editor\Unity.exe" set UNITY_EXE=D:\Unity\6000.0.48f1\Editor\Unity.exe
if not defined UNITY_EXE if exist "D:\Unity\6000.0.85f2\Editor\Unity.exe" set UNITY_EXE=D:\Unity\6000.0.85f2\Editor\Unity.exe
if not defined UNITY_EXE if exist "D:\Unity\6000.0.30f1\Editor\Unity.exe" set UNITY_EXE=D:\Unity\6000.0.30f1\Editor\Unity.exe
if not defined UNITY_EXE if exist "C:\Program Files\Unity\Hub\Editor\6000.0.48f1\Editor\Unity.exe" set UNITY_EXE=C:\Program Files\Unity\Hub\Editor\6000.0.48f1\Editor\Unity.exe

if not defined UNITY_EXE (
  echo.
  echo [!] Unity editor not found.
  echo     Installed editors are looked up under D:\Unity.
  echo     Run D:\Live2D\tools\install-unity.ps1 ^(needs a proxy^) or edit UNITY_EXE here.
  echo.
  pause
  exit /b 1
)

echo Using: "%UNITY_EXE%"
echo Project: "%PROJECT%"
echo.
echo If Unity asks to open the project with a non-matching editor, choose Continue.
echo First import needs network access ^(restores 4 git packages^) and can take a while.
echo.
start "" "%UNITY_EXE%" -projectPath "%PROJECT%"
exit /b 0
