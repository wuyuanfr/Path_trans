import time
import httpx
from backend.app.core.models.base import BaseTranslationModel, TranslationResult


class OpenAICompatModel(BaseTranslationModel):
    """OpenAI 兼容 API 后端（支持 OpenAI、Azure、本地 vLLM 等）"""

    def __init__(self, api_key: str, base_url: str, model: str, timeout: int = 120):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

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
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        elapsed_ms = int((time.monotonic() - start) * 1000)
        choice = data["choices"][0]
        translated = choice["message"]["content"].strip()
        usage = data.get("usage", {})
        tokens = usage.get("total_tokens", 0)

        return TranslationResult(
            translated_text=translated,
            model_backend="openai",
            model_name=self.model,
            tokens_used=tokens,
            duration_ms=elapsed_ms,
        )

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/models",
                    headers=self._headers,
                )
                return r.status_code == 200
        except Exception:
            return False
