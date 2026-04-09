from fastapi import APIRouter
from backend.app.config import get_settings
from backend.app.core.models.ollama import OllamaModel
from backend.app.core.models.openai_compat import OpenAICompatModel

router = APIRouter(prefix="/api/system", tags=["system"])
settings = get_settings()


@router.get("/status")
async def system_status():
    ollama = OllamaModel(base_url=settings.ollama_base_url, model=settings.ollama_model)
    ollama_ok = await ollama.health_check()

    openai_configured = bool(settings.openai_api_key)
    openai_ok = False
    if openai_configured:
        oai = OpenAICompatModel(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            model=settings.openai_model,
        )
        openai_ok = await oai.health_check()

    return {
        "models": {
            "ollama_ok": ollama_ok,
            "openai_ok": openai_ok,
            "openai_configured": openai_configured,
            "ollama_url": settings.ollama_base_url,
            "openai_url": settings.openai_base_url,
        },
        "config": {
            "default_backend": settings.default_model_backend,
            "ollama_model": settings.ollama_model,
            "openai_model": settings.openai_model,
            "max_batch_size": settings.max_batch_size,
            "timeout": settings.translation_timeout,
        },
    }
