@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo  TechHub Learning - http://127.0.0.1:5000
echo  Ctrl+C de dung server
echo ============================================
powershell -ExecutionPolicy Bypass -File "%~dp0scripts\run.ps1"
echo.
echo Server da dung. Nhan phim bat ky de dong cua so.
pause >nul
