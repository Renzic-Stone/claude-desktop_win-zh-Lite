@echo off
chcp 65001 >nul 2>&1
title Claude Desktop zh-CN Lite

echo ======================================
echo   Claude Desktop zh-CN Lite
echo   (JSON only, no chunk injection)
echo ======================================
echo.

cd /d "%~dp0"

REM =====================================================
REM  Step 0: 夺取 WindowsApps 权限（管理员运行时生效）
REM =====================================================
echo [0] Taking ownership of Claude resources...
for /d %%D in ("C:\Program Files\WindowsApps\Claude_*_x64__*") do (
    echo   Found: %%D
    takeown /F "%%D\app\resources" /R /D Y >nul 2>&1
    icacls "%%D\app\resources" /grant *S-1-5-32-545:(OI)(CI)M /T /C >nul 2>&1
)
echo.

echo [*] Killing Claude Desktop...
taskkill /f /im claude.exe 2>nul
echo.

python pure_patch.py %*
if %errorlevel% neq 0 (
    echo.
    echo ======================================
    echo   PATCH FAILED.
    echo   Right-click install.bat ^> Run as Administrator
    echo ======================================
    pause
    exit /b 1
)

echo.
echo ======================================
echo   Done! Restart Claude Desktop.
echo ======================================
echo   Restore: right-click restore.bat ^> Run as Administrator
pause
