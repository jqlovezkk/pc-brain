@echo off
chcp 65001 >nul
echo ========================================
echo   PC Brain - AI大脑系统
echo ========================================
echo.
cd /d "%~dp0"
python main.py
pause
