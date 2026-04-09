FROM python:3.13-slim

WORKDIR /app

# 系统依赖（最小化）
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 先复制 requirements，利用层缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制源码（静态文件已包含在其中）
COPY . .

# 创建数据目录
RUN mkdir -p /app/data/uploads

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "backend.app.main:app", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "2"]
