@echo off
chcp 936 >nul
title Stock Analysis Server - 重启中...

:: 查找占用 8501 端口的进程 PID
echo 正在查找占用 8501 端口的进程...
for /f "tokens=5" %%i in ('netstat -ano ^| findstr :8501') do (
    set PID=%%i
)

:: 如果找到 PID，则结束进程
if defined PID (
    echo 找到进程 PID: %PID%，正在强制终止...
    taskkill /PID %PID% /F >nul 2>&1
    if %errorlevel% == 0 (
        echo 进程 %PID% 已成功终止。
    ) else (
        echo 终止进程失败，请检查权限。
    )
) else (
    echo 8501 端口当前空闲，无需清理。
)

:: 等待端口释放
echo 等待端口释放...
timeout /t 3 >nul

:: 进入项目目录并启动服务
echo 正在启动 Streamlit 服务...
cd /d %~dp0stock-analysis
start "Stock Analysis Server" streamlit run src/web/app.py --server.headless=true

:: 等待服务启动
echo 等待服务启动...
timeout /t 5 >nul

:: 检查服务状态
curl -s http://localhost:8501/_stcore/health >nul 2>&1
if %errorlevel% == 0 (
    echo.
    echo ========================================
    echo   Stock Analysis Server 已启动成功!
    echo ========================================
    echo.
    echo   本地访问地址: http://localhost:8501
    echo   网络访问地址: http://127.0.0.1:8501
    echo.
    echo   提示: 如页面空白请按 Ctrl+F5 强制刷新
    echo ========================================
    echo.

    :: 自动打开浏览器
    start http://localhost:8501
) else (
    echo.
    echo ========================================
    echo   服务启动失败，请检查日志
    echo ========================================
    echo.
)

pause
