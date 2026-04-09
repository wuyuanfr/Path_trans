from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class TranslationResult:
    translated_text: str
    model_backend: str
    model_name: str
    tokens_used: int = 0
    duration_ms: int = 0
    segments_count: int = 1          # 改进④：实际翻译的分段数
    term_warnings: list[dict] = field(default_factory=list)  # 改进③：术语验证结果


class BaseTranslationModel(ABC):
    """所有翻译模型后端的统一抽象接口"""

    @abstractmethod
    async def translate(
        self,
        text: str,
        direction: str,
        system_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> TranslationResult:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        ...
