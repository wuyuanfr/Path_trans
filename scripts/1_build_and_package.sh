#!/usr/bin/env bash
# =============================================================================
# 第一步：在有网络的机器上执行
# 构建 Docker 镜像，下载 Ollama 模型，打包为 tar 文件
# =============================================================================
set -e

# ── 配置 ──────────────────────────────────────────────────────────────────────
MODEL="${OLLAMA_MODEL:-qwen2.5:7b}"   # 改为 qwen2.5:72b 如需更大模型
OUTPUT_DIR="./deploy"
APP_IMAGE="medical-translator:latest"
OLLAMA_IMAGE="ollama/ollama:latest"

echo "========================================"
echo "  医学翻译平台 - 离线部署打包脚本"
echo "  目标模型: $MODEL"
echo "========================================"

mkdir -p "$OUTPUT_DIR"

# ── 1. 构建应用镜像 ──────────────────────────────────────────────────────────
echo ""
echo "[1/5] 构建应用 Docker 镜像..."
docker build -t "$APP_IMAGE" .
echo "✓ 应用镜像构建完成"

# ── 2. 拉取 Ollama 镜像 ──────────────────────────────────────────────────────
echo ""
echo "[2/5] 拉取 Ollama 镜像..."
docker pull "$OLLAMA_IMAGE"
echo "✓ Ollama 镜像拉取完成"

# ── 3. 下载 Ollama 模型到 volume ─────────────────────────────────────────────
echo ""
echo "[3/5] 下载模型 $MODEL（可能需要较长时间）..."
docker run --rm \
  -v medical_translator_ollama_models:/root/.ollama \
  "$OLLAMA_IMAGE" \
  ollama pull "$MODEL"
echo "✓ 模型下载完成"

# ── 4. 保存 Docker 镜像为 tar ────────────────────────────────────────────────
echo ""
echo "[4/5] 导出 Docker 镜像..."
docker save "$APP_IMAGE" "$OLLAMA_IMAGE" | gzip > "$OUTPUT_DIR/images.tar.gz"
echo "✓ 镜像已保存到 $OUTPUT_DIR/images.tar.gz"

# ── 5. 导出 Ollama 模型数据 ──────────────────────────────────────────────────
echo ""
echo "[5/5] 导出模型数据..."
# 使用临时容器打包 volume 内容
docker run --rm \
  -v medical_translator_ollama_models:/data \
  -v "$(pwd)/$OUTPUT_DIR":/output \
  alpine \
  tar czf /output/ollama_models.tar.gz -C /data .
echo "✓ 模型数据已保存到 $OUTPUT_DIR/ollama_models.tar.gz"

# ── 复制部署所需文件 ─────────────────────────────────────────────────────────
cp docker-compose.yml "$OUTPUT_DIR/"
cp .env.example "$OUTPUT_DIR/.env"
cp scripts/2_deploy_offline.sh "$OUTPUT_DIR/deploy.sh"
chmod +x "$OUTPUT_DIR/deploy.sh"

# 写入模型名称供部署时使用
echo "$MODEL" > "$OUTPUT_DIR/model_name.txt"

# ── 打印摘要 ─────────────────────────────────────────────────────────────────
echo ""
echo "========================================"
echo "  打包完成！"
echo "========================================"
echo ""
echo "输出文件："
ls -lh "$OUTPUT_DIR/"
echo ""
TOTAL=$(du -sh "$OUTPUT_DIR" | cut -f1)
echo "总大小: $TOTAL"
echo ""
echo "下一步："
echo "  将 $OUTPUT_DIR/ 目录整体拷贝到院内机器（U盘/内网传输）"
echo "  在院内机器上执行: bash deploy.sh"
echo ""
