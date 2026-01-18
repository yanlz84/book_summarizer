#!/bin/bash

echo "========================================"
echo "  书籍摘要生成器 - 启动脚本"
echo "========================================"

echo ""
echo "[1/3] 检查Ollama服务..."
if ! pgrep -f "ollama serve" > /dev/null; then
    echo "启动Ollama服务..."
    ollama serve &
    sleep 3
fi

echo "[2/3] 启动Flask应用..."
echo "请在浏览器访问：http://localhost:5000"
echo ""

python app.py
