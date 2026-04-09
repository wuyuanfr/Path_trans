#!/usr/bin/env bash
# =============================================================================
# 应用更新脚本（仅更新 App，不动 Ollama 模型）
# 适用于只改了代码需要重新部署的情况
# =============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "正在更新医学翻译平台应用..."

cd "$SCRIPT_DIR"

if [ -f "images.tar.gz" ]; then
  echo "加载新镜像..."
  docker load < images.tar.gz
fi

echo "重启应用容器..."
docker compose up -d --no-deps app

echo "✓ 应用更新完成"
docker compose ps
