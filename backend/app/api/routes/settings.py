from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import SettingsDep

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
                configured=settings.openai_api_key is not None,
            ),
            ProviderInfo(
                name="gemini",
                model=settings.gemini_model,
                configured=settings.gemini_api_key is not None,
            ),
        ],
        max_rows=settings.max_result_rows,
        timeout_ms=settings.query_timeout_ms,
    )
