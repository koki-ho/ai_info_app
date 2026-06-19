from app.config import settings
from app.llm.base import ArticleCollector


def get_collector() -> ArticleCollector:
    match settings.llm_provider:
        case "anthropic":
            from app.llm.anthropic_ import AnthropicCollector

            return AnthropicCollector(model=settings.llm_model)
        case "gemini":
            from app.llm.gemini_ import GeminiCollector, _DEFAULT_MODEL

            # llm_model が Claude 用デフォルト値のままの場合は Gemini デフォルトへ差し替え
            model = settings.llm_model if not settings.llm_model.startswith("claude-") else _DEFAULT_MODEL
            return GeminiCollector(model=model)
        case _:
            raise ValueError(f"unknown LLM provider: {settings.llm_provider}")
