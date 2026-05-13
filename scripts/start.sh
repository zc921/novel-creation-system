#!/bin/bash
set -e

echo "=== 全流程小说与配套剧本创作多Agent系统 ==="
echo "启动中..."

if [ ! -f .env ]; then
    echo "警告: .env 文件不存在，正在从示例创建..."
    cp .env.example .env
    echo "请编辑 .env 文件配置必要参数后重新启动"
    exit 1
fi

if [ "$1" = "dev" ]; then
    echo "以开发模式启动..."
    uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
elif [ "$1" = "docker" ]; then
    echo "以Docker模式启动..."
    docker-compose up -d
else
    echo "以生产模式启动..."
    uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4
fi
