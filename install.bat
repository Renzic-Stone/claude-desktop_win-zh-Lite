@echo off
chcp 65001 >nul 2>&1
title Claude Desktop Pure zh-CN

echo ======================================
echo   Claude Desktop Pure zh-CN Patch
echo   (No chunk injection, no lag)
echo ======================================
echo.

cd /d "%~dp0"

echo [*] Killing Claude Desktop...
taskkill /f /im claude.exe 2>nul
echo.

python pure_patch.py %*
if %errorlevel% neq 0 (
    echo.
    echo PATCH FAILED. Right-click this bat ^> Run as Administrator.
    pause
    exit /b 1
)

echo.
echo ======================================
echo   Done! Restart Claude Desktop.
echo ======================================
echo   Restore: right-click restore.bat ^> Run as Administrator
pause
