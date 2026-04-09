# 部署指南

## 本地开发

```bash
pip install -r requirements.txt
python run.py
# 访问 http://localhost:8000
```

## Docker 离线打包部署（院内标准流程）

### 第一步：有网络的机器上打包

```bash
# 选择模型（根据院内机器显存）
# 7b  → CPU 可运行 或 ≥8GB 显存
# 14b → ≥16GB 显存
# 72b → ≥48GB 显存（专业工作站）
export OLLAMA_MODEL=qwen2.5:7b

bash scripts/1_build_and_package.sh
```

输出：`deploy/` 目录（含镜像 tar + 模型数据 tar）

### 第二步：传输到院内机器

通过 U 盘或内网共享传输整个 `deploy/` 目录。

### 第三步：院内机器部署

前提：已安装 Docker Engine（离线安装包可从官网提前下载）

```bash
bash deploy/deploy.sh
```

访问 `http://院内机器IP:8000`

### GPU 加速（NVIDIA）

```bash
# 部署时
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

需提前安装 NVIDIA Container Toolkit。

## 模型选型建议

| 模型 | 显存需求 | 翻译速度 | 质量 | 适用场景 |
|------|---------|---------|------|---------|
| qwen2.5:7b | 8GB | 快 | 良好 | 日常使用、CPU 机器 |
| qwen2.5:14b | 16GB | 中等 | 优秀 | 推荐默认 |
| qwen2.5:72b | 48GB+ | 慢 | 极佳 | 高精度要求 |
| deepseek-r1:14b | 16GB | 中等 | 优秀 | 复杂长文本 |

## 数据持久化

Docker 部署时数据存储在命名 volume：
- `app_data` — SQLite 数据库 + 上传文件
- `ollama_models` — Ollama 模型权重

备份：
```bash
# 备份数据库
docker run --rm \
  -v medical_translator_app_data:/data \
  -v $(pwd):/backup \
  alpine tar czf /backup/app_data_backup.tar.gz -C /data .
```

## 常用运维命令

```bash
docker compose ps               # 查看服务状态
docker compose logs -f app      # 查看应用日志
docker compose logs -f ollama   # 查看 Ollama 日志
docker compose restart app      # 重启应用（不重启 Ollama）
docker compose stop             # 停止所有服务
docker compose start            # 启动所有服务
```

## 更新应用（不动模型）

```bash
# 在有网机器重新打包（只打包 app 镜像）
docker build -t medical-translator:latest .
docker save medical-translator:latest | gzip > new_app_image.tar.gz

# 院内机器
docker load < new_app_image.tar.gz
docker compose up -d --no-deps app
```
