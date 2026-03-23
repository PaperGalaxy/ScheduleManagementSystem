@echo off
chcp 65001 >nul
title 校园作息管理系统

:: 强制进入脚本所在目录
cd /d "%~dp0"

cls
echo.
echo ==============================================
echo            🚀 校园作息管理系统
echo ==============================================
echo.

:: 1. 检查Python
echo [1/7] 🔍 检查Python环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 错误：未检测到Python，请先安装Python
    pause
    exit /b 1
)
echo ✅ Python环境正常
echo.

:: 2. 虚拟环境
echo [2/7] 📦 检查虚拟环境...
if not exist "venv" (
    echo 正在创建虚拟环境...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo ❌ 虚拟环境创建失败
        pause
        exit /b 1
    )
    echo ✅ 虚拟环境创建完成
) else (
    echo ✅ 虚拟环境已存在
)
echo.

:: 3. 激活虚拟环境
echo [3/7] 🔧 激活虚拟环境...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo ❌ 虚拟环境激活失败
    pause
    exit /b 1
)
echo ✅ 虚拟环境激活成功
echo.

:: 4. 安装依赖
echo [4/7] 📥 检查并安装项目依赖...
pip install flask flask-sqlalchemy flask-cors python-dotenv werkzeug -i https://pypi.tuna.tsinghua.edu.cn/simple >nul 2>&1
echo ✅ 依赖安装完成
echo.

:: 5. 初始化数据库
echo [5/7] 🗄️  初始化数据库...
python init_database.py
if %errorlevel% neq 0 (
    echo ❌ 数据库初始化失败
    pause
    exit /b 1
)
echo ✅ 数据库初始化完成
echo.

:: 6. 启动服务
echo [6/7] 🚀 启动后端服务...
echo    服务将在3秒后启动，请勿关闭此窗口
timeout /t 3 /nobreak >nul

:: 后台启动服务
start "校园作息管理系统后端" cmd /k "cd /d %~dp0 && call venv\Scripts\activate.bat && python run.py"

:: 7. 自动打开浏览器
echo.
echo [7/7] 🌐 正在打开浏览器...
echo    等待服务启动，3秒后自动打开测试页面
timeout /t 3 /nobreak >nul

start http://127.0.0.1:5001/api/auth/test

echo.
echo ✅ 启动完成！浏览器已自动打开
echo.
echo [提示]
echo 1. 后端服务在新窗口运行，关闭新窗口即可停止服务
echo 2. 此窗口可以直接关闭，不影响服务运行
echo.
pause