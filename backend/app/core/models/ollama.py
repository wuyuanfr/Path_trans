import time
import httpx
from backend.app.core.models.base import BaseTranslationModel, TranslationResult


class OllamaModel(BaseTranslationModel):
    """Ollama 本地模型后端（支持 Qwen、DeepSeek 等）"""

    def __init__(self, base_url: str, model: str, timeout: int = 120):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    async def translate(
        self,
        text: str,
        direction: str,
        system_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> TranslationResult:
        start = time.monotonic()
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        elapsed_ms = int((time.monotonic() - start) * 1000)
        message = data.get("message", {})
        translated = message.get("content", "").strip()
        tokens = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)

        return TranslationResult(
            translated_text=translated,
            model_backend="ollama",
            model_name=self.model,
            tokens_used=tokens,
            duration_ms=elapsed_ms,
        )

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(f"{self.base_url}/api/tags")
                return r.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(f"{self.base_url}/api/tags")
                r.raise_for_status()
                return [m["name"] for m in r.json().get("models", [])]
        except Exception:
            return []
