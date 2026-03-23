@echo off
chcp 65001 >nul
title 校园智能作息管理系统

:: 强制切换到脚本所在目录
cd /d "%~dp0"

cls
echo.
echo ============================================================
echo   🎓 校园智能作息管理系统
echo   One-Click Launcher
echo ============================================================
echo.

:: 第1步：检查Python
echo [1/5] 检查Python环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到Python！请先安装Python。
    pause
    exit /b 1
)
echo [OK] Python环境正常。
echo.

:: 第2步：设置后端
echo [2/5] 设置后端...
cd backend
if not exist "venv" (
    echo 正在创建虚拟环境...
    python -m venv venv
)
call venv\Scripts\activate.bat
echo 正在从 requirements.txt 安装依赖...
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
echo 正在初始化数据库...
python init_database.py
echo [OK] 后端设置完成。
echo.

:: 第3步：启动后端服务
echo [3/5] 启动后端服务...
echo [提示] 后端将在新窗口运行。
echo [提示] 请勿关闭后端窗口。
echo.
start "校园智能作息管理系统-后端" cmd /k "cd /d %~dp0backend && call venv\Scripts\activate.bat && python run.py"

:: 回到根目录
cd /d "%~dp0"

:: 第4步：等待后端启动
echo [4/5] 等待后端服务启动...
echo 请稍候...
timeout /t 5 /nobreak >nul

:: 第5步：打开前端
echo [5/5] 正在打开前端页面...
start "" "%~dp0frontend\login.html"

echo.
echo ============================================================
echo   [成功] 系统启动成功！
echo ============================================================
echo.
echo 📋 使用说明：
echo    1. 后端在新窗口运行，关闭新窗口即可停止服务。
echo    2. 前端登录页面已自动打开。
echo    3. 此窗口可以直接关闭。
echo.
echo 🧪 测试账号：
echo    学生：student01 / student123
echo    班主任：teacher01 / teacher123
echo    系统管理员：admin / admin123
echo.
pause