#!/usr/bin/env bash
# =============================================================================
# 第二步：在院内无网络机器上执行
# 加载 Docker 镜像，恢复模型数据，启动服务
# =============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODEL=$(cat "$SCRIPT_DIR/model_name.txt" 2>/dev/null || echo "qwen2.5:7b")

echo "========================================"
echo "  医学翻译平台 - 离线部署"
echo "  模型: $MODEL"
echo "========================================"

# ── 1. 检查 Docker ───────────────────────────────────────────────────────────
if ! command -v docker &>/dev/null; then
  echo "✗ 未检测到 Docker，请先安装 Docker Engine"
  exit 1
fi
if ! docker compose version &>/dev/null; then
  echo "✗ 未检测到 Docker Compose，请安装 docker-compose-plugin"
  exit 1
fi
echo "✓ Docker 环境正常"

# ── 2. 加载 Docker 镜像 ──────────────────────────────────────────────────────
echo ""
echo "[1/4] 加载 Docker 镜像（首次约需 2-5 分钟）..."
if [ -f "$SCRIPT_DIR/images.tar.gz" ]; then
  docker load < "$SCRIPT_DIR/images.tar.gz"
  echo "✓ 镜像加载完成"
else
  echo "✗ 未找到 images.tar.gz，请确认文件完整"
  exit 1
fi

# ── 3. 恢复 Ollama 模型数据 ──────────────────────────────────────────────────
echo ""
echo "[2/4] 恢复模型数据..."
if [ -f "$SCRIPT_DIR/ollama_models.tar.gz" ]; then
  # 创建 volume（如已存在则跳过）
  docker volume create medical_translator_ollama_models 2>/dev/null || true
  # 解压到 volume
  docker run --rm \
    -v medical_translator_ollama_models:/data \
    -v "$SCRIPT_DIR":/backup \
    alpine \
    tar xzf /backup/ollama_models.tar.gz -C /data
  echo "✓ 模型数据恢复完成"
else
  echo "⚠ 未找到 ollama_models.tar.gz，跳过模型恢复"
  echo "  服务启动后可手动拉取模型（需网络）："
  echo "  docker exec medical-translator-ollama ollama pull $MODEL"
fi

# ── 4. 配置环境变量 ──────────────────────────────────────────────────────────
echo ""
echo "[3/4] 配置环境..."
cd "$SCRIPT_DIR"
if [ ! -f ".env" ]; then
  cp .env.example .env 2>/dev/null || touch .env
fi
# 确保模型名称与打包时一致
sed -i "s/^OLLAMA_MODEL=.*/OLLAMA_MODEL=$MODEL/" .env || true
echo "OLLAMA_MODEL=$MODEL" >> .env
echo "✓ 环境配置完成（可编辑 .env 文件调整参数）"

# ── 5. 启动服务 ──────────────────────────────────────────────────────────────
echo ""
echo "[4/4] 启动服务..."
docker compose up -d
echo ""
echo "等待服务就绪..."
sleep 5

# 健康检查
MAX_WAIT=60
WAITED=0
while [ $WAITED -lt $MAX_WAIT ]; do
  if curl -sf http://localhost:8000/ >/dev/null 2>&1; then
    break
  fi
  sleep 3
  WAITED=$((WAITED + 3))
done

# ── 部署结果 ─────────────────────────────────────────────────────────────────
echo ""
echo "========================================"
if curl -sf http://localhost:8000/ >/dev/null 2>&1; then
  echo "  ✓ 部署成功！"
  echo ""
  # 获取本机 IP
  HOST_IP=$(hostname -I 2>/dev/null | awk '{print $1}' || echo "localhost")
  echo "  访问地址:"
  echo "    本机:    http://localhost:8000"
  echo "    局域网:  http://$HOST_IP:8000"
else
  echo "  ⚠ 服务可能仍在启动中，请稍后访问 http://localhost:8000"
  echo ""
  echo "  查看日志: docker compose logs -f"
fi
echo "========================================"
echo ""
echo "管理命令："
echo "  停止服务:  docker compose stop"
echo "  查看日志:  docker compose logs -f app"
echo "  重启服务:  docker compose restart"
echo ""
