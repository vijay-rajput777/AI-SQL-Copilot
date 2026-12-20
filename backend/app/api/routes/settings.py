from fastapi import APIRouter
from pydantic import BaseModel, SecretStr

from app.api.deps import SettingsDep


def _has_key(key: SecretStr | None) -> bool:
    # Compose passes unset keys as empty strings, which must not count as configured.
    return key is not None and bool(key.get_secret_value())


router = APIRouter(tags=["settings"])


class ProviderInfo(BaseModel):
    name: str
    model: str
    configured: bool


class SettingsResponse(BaseModel):
    default_provider: str
    providers: list[ProviderInfo]
    max_rows: int
    timeout_ms: int


@router.get("/settings", response_model=SettingsResponse)
def get_app_settings(settings: SettingsDep) -> SettingsResponse:
    """Non-secret configuration only; API keys are never returned."""
    return SettingsResponse(
        default_provider=settings.default_ai_provider,
        providers=[
            ProviderInfo(
                name="openai",
                model=settings.openai_model,
                configured=_has_key(settings.openai_api_key),
            ),
            ProviderInfo(
                name="gemini",
                model=settings.gemini_model,
                configured=_has_key(settings.gemini_api_key),
            ),
        ],
        max_rows=settings.max_result_rows,
        timeout_ms=settings.query_timeout_ms,
    )
