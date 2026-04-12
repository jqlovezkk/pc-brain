@echo off
chcp 65001 >nul
echo ============================================
echo    PC Brain Web UI 启动脚本
echo ============================================
echo.

echo [1/4] 检查依赖...
python -c "import fastapi" 2>nul
if errorlevel 1 (
    echo [*] 正在安装Web依赖...
    pip install fastapi uvicorn websockets jinja2 python-multipart pyyaml -q
    echo [√] 依赖安装完成
) else (
    echo [√] 依赖已存在
)

echo.
echo [2/4] 创建必要目录...
if not exist "data" mkdir data
if not exist "photos" mkdir photos
if not exist "models" mkdir models
if not exist "static" mkdir static
echo [√] 目录创建完成

echo.
echo [3/4] 检查配置文件...
if not exist "config\hardware.yaml" (
    echo [!] 警告: 配置文件 config\hardware.yaml 不存在
)
if not exist "config\soul_config.json" (
    echo [!] 警告: 配置文件 config\soul_config.json 不存在
)
echo [√] 配置检查完成

echo.
echo [4/4] 启动PC Brain Web服务...
echo.
echo ============================================
echo    访问地址: http://localhost:8080
echo    API文档:  http://localhost:8080/docs
echo ============================================
echo.
echo 按 Ctrl+C 停止服务
echo.

cd /d "%~dp0"
python -m src.ui.web_app

pause
