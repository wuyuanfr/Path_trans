# 新增功能指南

## 新增翻译模型后端

1. 在 `backend/app/core/models/` 新建文件，继承 `BaseTranslationModel`：

```python
from backend.app.core.models.base import BaseTranslationModel, TranslationResult

class MyModel(BaseTranslationModel):
    async def translate(self, text, direction, system_prompt, temperature, max_tokens) -> TranslationResult:
        # 调用你的模型 API
        ...
        return TranslationResult(translated_text=..., model_backend="my_model", model_name=..., ...)

    async def health_check(self) -> bool:
        ...
```

2. 在 `backend/app/core/translator.py` 的 `get_model()` 中注册：

```python
elif backend == "my_model":
    key = f"my_model:{model_name}"
    if key not in _model_cache:
        _model_cache[key] = MyModel(...)
```

3. 在 `config.py` 添加对应配置项。
4. 在前端 `index.html` 的模型选择器 `<select>` 中添加 `<option>`。

## 新增文件格式支持

1. 在 `backend/app/core/processors/` 新建处理器（参考 `csv_proc.py`）：
   - `read_xxx(file_path) -> list[str]` — 读取并返回文本段列表
   - `write_output(segments, output_path)` — 写回结果

2. 在 `backend/app/tasks/batch_worker.py` 的 `run_batch_task()` 添加分支：

```python
elif task.source_format == "xxx":
    await _process_xxx(task, db)
```

3. 在 `backend/app/api/documents.py` 的 `upload_and_translate()` 中将扩展名加入白名单。

## 新增 API 端点

1. 在 `backend/app/api/` 对应文件中添加路由函数。
2. 若新建文件，在 `backend/app/main.py` 中 `include_router()`。
3. 不需要单独的前端构建步骤——模板直接用 `fetch()` 或 HTMX 调用即可。

## 新增数据库表

1. 在 `backend/app/db/models.py` 添加 SQLAlchemy 模型类（继承 `Base`）。
2. 重启应用，`init_db()` 会自动 `CREATE TABLE IF NOT EXISTS`。
3. 无需手写迁移脚本（开发阶段）；生产环境如需零停机迁移，考虑引入 Alembic。

## 新增前端静态资源

**必须本地化，禁止 CDN：**

```bash
# 下载到 vendor 目录
curl -sL https://unpkg.com/some-lib/dist/lib.min.js \
  -o frontend/static/vendor/lib.min.js

# 在 base.html 中引用
<script src="/static/vendor/lib.min.js"></script>
```

## 新增医学术语

批量导入（推荐）：

```bash
python scripts/import_terms.py \
  --file my_terms.csv \
  --direction en_to_zh \
  --domain pathology
```

CSV 格式：`source_term,target_term,definition`（definition 可选）

单条添加：通过 Web UI → 术语库 → 添加术语。
