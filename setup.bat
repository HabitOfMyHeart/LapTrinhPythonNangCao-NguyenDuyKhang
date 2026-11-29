@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo  TechHub Learning - cai dat lan dau
echo  Can Python 3.13 va MySQL 8.0
echo ============================================
powershell -ExecutionPolicy Bypass -File "%~dp0scripts\setup.ps1"
echo.
echo Nhan phim bat ky de dong cua so.
pause >nul
