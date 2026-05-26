#!/bin/bash
set -e

echo "=== 团队日程管理工具 ==="
echo ""

# Install backend dependencies
echo "[1/4] 安装后端依赖..."
cd "$(dirname "$0")/backend"
pip install -r requirements.txt -q

# Start backend
echo "[2/4] 启动后端服务..."
python run.py &
BACKEND_PID=$!
echo "  后端 PID: $BACKEND_PID"

# Install frontend dependencies
echo "[3/4] 安装前端依赖..."
cd "../frontend"
npm install --silent 2>/dev/null

# Start frontend
echo "[4/4] 启动前端服务..."
npm run dev &
FRONTEND_PID=$!
echo "  前端 PID: $FRONTEND_PID"

echo ""
echo "========================================="
echo "  启动成功!"
echo "  前端: http://localhost:5173"
echo "  后端API: http://localhost:8000"
echo "  API文档: http://localhost:8000/docs"
echo ""
echo "  测试账号: alice / bob / carol / david / eve / frank"
echo "  密码: password123"
echo ""
echo "  按 Ctrl+C 停止所有服务"
echo "========================================="

cleanup() {
    echo ""
    echo "正在停止服务..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM
wait
