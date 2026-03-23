#!/bin/bash
# School Schedule System Backend Launcher for Mac/Linux
set -euo pipefail

# 自动进入脚本所在的backend目录，cd失败直接退出
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1

clear
echo "=============================================="
echo "             校园作息管理系统"
echo "=============================================="
echo ""

# --------------------------
# 1. 检查Python环境
# --------------------------
echo "[1/6] 检查Python环境..."
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误：未检测到Python3，请先安装Python3"
    read -r -p "按回车键退出"
    exit 1
fi
echo "✅ Python环境正常"

# --------------------------
# 2. 虚拟环境处理
# --------------------------
echo ""
echo "[2/6] 检查虚拟环境..."
if [ ! -d "venv" ]; then
    echo "正在创建虚拟环境..."
    python3 -m venv venv
    echo "✅ 虚拟环境创建完成"
else
    echo "✅ 虚拟环境已存在"
fi

# --------------------------
# 3. 激活虚拟环境
# --------------------------
echo ""
echo "[3/6] 激活虚拟环境..."
# shellcheck source=/dev/null
source venv/bin/activate
echo "✅ 虚拟环境激活成功"

# --------------------------
# 4. 安装依赖
# --------------------------
echo ""
echo "[4/6] 检查并安装项目依赖..."
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
echo "✅ 依赖安装完成"

# --------------------------
# 5. 初始化数据库
# --------------------------
echo ""
echo "[5/6] 初始化数据库..."
python3 init_database.py
echo "✅ 数据库初始化完成"

# --------------------------
# 6. 启动服务+自动打开网页
# --------------------------
echo ""
echo "=============================================="
echo "✅ 所有准备工作完成！"
echo "📡 服务地址：http://127.0.0.1:5001"
echo "🧪 测试接口：http://127.0.0.1:5001/api/auth/test"
echo "=============================================="
echo ""
echo "[提示] 按 Ctrl+C 停止服务，或关闭此窗口"
echo ""

# 等待1秒，确保环境就绪
sleep 1

# 后台启动服务，记录PID
python3 run.py &
BACKEND_PID=$!

# 等待2秒，让服务完全启动
echo "正在启动服务，2秒后自动打开浏览器..."
sleep 2

# 自动打开浏览器，适配Mac和Linux
if [[ "$OSTYPE" == "darwin"* ]]; then
    open "http://127.0.0.1:5001/api/auth/test"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    xdg-open "http://127.0.0.1:5001/api/auth/test"
fi

# 等待服务进程，保持窗口打开
wait "$BACKEND_PID"