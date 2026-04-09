# 医学翻译平台 — Agent 协作手册

## 项目简介

部署在医院内网的医学翻译工具，支持 EN↔ZH 双向翻译。
核心约束：**完全离线运行**，所有外部依赖必须本地化。

## 快速启动（本地开发）

```bash
pip install -r requirements.txt
python run.py            # → http://localhost:8000
```

数据库和种子术语在首次启动时自动初始化，无需额外操作。

## 项目结构

```
backend/app/
├── api/           # FastAPI 路由层（translate, documents, terminology, system）
├── core/
│   ├── models/    # 模型后端（base.py 定义接口，ollama.py / openai_compat.py 实现）
│   ├── processors/ # 文件格式处理（csv_proc.py, txt_proc.py）
│   ├── terminology.py  # 术语匹配 + Prompt 注入
│   └── translator.py   # 翻译引擎统一入口
├── db/            # SQLAlchemy 模型 + 数据库连接
├── tasks/         # 后台任务（batch_worker.py, seed.py）
└── main.py        # FastAPI app，挂载路由和静态文件

frontend/
├── static/vendor/ # Tailwind / HTMX / Alpine（本地文件，禁止改为 CDN）
└── templates/     # Jinja2 模板（base.html + pages/）
```

## 翻译管道（核心流程）

```
用户请求
  → translate.py:translate_text()
  → terminology.py:find_matching_terms()   # 在文本中匹配已知术语
  → terminology.py:build_system_prompt()   # 构建含术语约束的 System Prompt
  → models/ollama.py 或 openai_compat.py   # 调用模型 API
  → 保存 TranslationRecord 到数据库
  → 返回结果
```

## 硬性约束（必须遵守）

### 离线优先
- **禁止**在模板中使用任何 CDN 链接（`cdn.tailwindcss.com`、`unpkg.com` 等）
- 所有前端资源必须在 `frontend/static/vendor/` 中
- 新增 JS/CSS 库：先下载到 vendor 目录，再引用

### 新增模型后端
- 继承 `backend/app/core/models/base.py` 的 `BaseTranslationModel`
- 必须实现 `translate()` 和 `health_check()` 两个方法
- 在 `translator.py:get_model()` 中注册

### 新增文件格式支持
- 在 `backend/app/core/processors/` 新建处理器文件
- 在 `batch_worker.py:run_batch_task()` 的 format 分支中注册

### 数据库
- 使用 SQLAlchemy ORM，不要裸写 SQL
- 新增表：在 `db/models.py` 添加模型，`init_db()` 会自动建表

### 前端交互模式
- 简单状态用 Alpine.js（`x-data`）
- 服务器驱动的动态内容用 HTMX
- 不引入 npm / Node.js / 构建工具

## 环境变量

所有配置通过 `.env` 文件（从 `.env.example` 复制）：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama 服务地址 |
| `OLLAMA_MODEL` | `qwen2.5:7b` | 本地模型名称 |
| `DEFAULT_MODEL_BACKEND` | `ollama` | `ollama` 或 `openai` |
| `DATABASE_URL` | `sqlite:///./data/translator.db` | 支持 PostgreSQL |
| `TRANSLATION_TIMEOUT` | `120` | 单次翻译超时（秒） |

Docker 环境中 `OLLAMA_BASE_URL` 自动设为 `http://ollama:11434`。

## Docker 离线打包

```bash
# 有网机器：打包
export OLLAMA_MODEL=qwen2.5:7b
bash scripts/1_build_and_package.sh   # 输出 deploy/ 目录

# 院内机器：部署
bash deploy/deploy.sh
```

## Windows 开发注意事项

- 终端编码为 CP936，中文 `repr()` 输出会乱码，属正常现象
- 验证中文内容用 `sys.stdout.buffer.write(...encode('utf-8'))`
- Starlette 1.0 `TemplateResponse` 签名：`(request, "name.html", context_dict)`

## 术语库

- 启动时自动种入 105 条内置医学术语（病理学、检验科、放射科）
- 支持 CSV 导入：`source_term, target_term[, definition]` 格式
- 术语会在翻译前自动注入 System Prompt，提升专业性
