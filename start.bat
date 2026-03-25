@echo off
echo ========================================
echo 物联网设备智能识别系统
echo ========================================
echo.

cd /d "%~dp0"

echo [1/3] 安装依赖...
pip install -r requirements.txt
if errorlevel 1 (
    echo 依赖安装失败！
    pause
    exit /b 1
)

echo.
echo [2/3] 显示可用算法...
python train.py --list-models

echo.
echo [3/3] 启动Web服务...
echo.
echo 服务启动后，请访问: http://localhost:5000
echo 按 Ctrl+C 停止服务
echo.
python app.py

pause
