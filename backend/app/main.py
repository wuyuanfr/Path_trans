from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from backend.app.config import get_settings
from backend.app.db.database import init_db
from backend.app.api import translate, documents, terminology, system
from backend.app.tasks.seed import seed_medical_terms

settings = get_settings()

BASE_DIR = Path(__file__).resolve().parent.parent.parent

app = FastAPI(
    title=settings.app_name,
    description="医院内部医学翻译平台",
    version="1.0.0",
)

# Static files (vendor JS/CSS - offline safe)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "frontend" / "static")), name="static")

# Templates
templates = Jinja2Templates(directory=str(BASE_DIR / "frontend" / "templates"))

# API Routers
app.include_router(translate.router)
app.include_router(documents.router)
app.include_router(terminology.router)
app.include_router(system.router)


@app.on_event("startup")
async def startup():
    init_db()
    await seed_medical_terms()


# ── Page Routes ──────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def page_index(request: Request):
    return templates.TemplateResponse(request, "pages/index.html")


@app.get("/batch", response_class=HTMLResponse)
async def page_batch(request: Request):
    return templates.TemplateResponse(
        request,
        "pages/batch.html",
        {"max_batch_size": settings.max_batch_size},
    )


@app.get("/terminology", response_class=HTMLResponse)
async def page_terminology(request: Request):
    return templates.TemplateResponse(request, "pages/terminology.html")


@app.get("/history", response_class=HTMLResponse)
async def page_history(request: Request):
    return templates.TemplateResponse(request, "pages/history.html")


@app.get("/settings", response_class=HTMLResponse)
async def page_settings(request: Request):
    return templates.TemplateResponse(request, "pages/settings.html")
