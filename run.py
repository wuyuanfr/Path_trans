"""项目启动入口"""
import uvicorn
from backend.app.config import get_settings

settings = get_settings()

if __name__ == "__main__":
    uvicorn.run(
        "backend.app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
    )
