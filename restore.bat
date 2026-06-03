@echo off
chcp 65001 >nul 2>&1
title Claude Desktop Pure zh-CN Restore

echo ======================================
echo   Restoring English...
echo ======================================
echo.

cd /d "%~dp0"
taskkill /f /im claude.exe 2>nul
python pure_patch.py --restore

echo.
pause
