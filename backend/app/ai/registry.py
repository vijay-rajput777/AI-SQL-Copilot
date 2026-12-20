from app.ai.base import LlmProvider
from app.ai.http_providers import GeminiProvider, OpenAIProvider
from app.core.config import Settings
from app.core.errors import AppError


class ProviderNotConfiguredError(AppError):
    code = "PROVIDER_NOT_CONFIGURED"
    status_code = 400


def build_provider(settings: Settings, name: str | None, model: str | None) -> LlmProvider:
    name = name or settings.default_ai_provider
    if name == "openai" and settings.openai_api_key and settings.openai_api_key.get_secret_value():
        return OpenAIProvider(settings.openai_api_key, model or settings.openai_model)
    if name == "gemini" and settings.gemini_api_key and settings.gemini_api_key.get_secret_value():
        return GeminiProvider(settings.gemini_api_key, model or settings.gemini_model)
    raise ProviderNotConfiguredError(f"AI provider '{name}' is not configured")
