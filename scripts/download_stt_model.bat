@echo off
chcp 65001 >nul
echo ============================================================
echo   Sherpa-ONNX SenseVoice 模型下载工具
echo ============================================================
echo.
echo 模型大小约 900MB，首次下载需要几分钟...
echo.

cd /d "%~dp0.."

python -c "import os; from huggingface_hub import snapshot_download; model_path='models/sherpa-onnx-sense-voice'; os.makedirs(model_path, exist_ok=True); print(f'下载 sherpa-onnx-sense-voice 模型到: {os.path.abspath(model_path)}...'); snapshot_download(repo_id='csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2025-09-09', local_dir=model_path); print(f'下载完成！模型路径: {os.path.abspath(model_path)}'); print('请重新启动 PC Brain 系统使 STT 生效。')"

echo.
pause
