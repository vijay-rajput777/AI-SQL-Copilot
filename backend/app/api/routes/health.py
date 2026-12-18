from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.api.deps import AppEngineDep, PingerDep, ReadonlyEngineDep, SettingsDep

router = APIRouter(tags=["health"])

Status = Literal["ok", "unavailable"]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    environment: str
    demo_db: Status
    app_db: Status
    ai_providers_configured: list[str]


@router.get("/health", response_model=HealthResponse)
def health(
    response: Response,
    settings: SettingsDep,
    readonly_engine: ReadonlyEngineDep,
    app_engine: AppEngineDep,
    ping: PingerDep,
) -> HealthResponse:
    demo_ok = ping(readonly_engine)
    app_ok = ping(app_engine)
    providers = [
        name
        for name, key in (("openai", settings.openai_api_key), ("gemini", settings.gemini_api_key))
        if key is not None and key.get_secret_value()
    ]
    healthy = demo_ok and app_ok
    if not healthy:
        response.status_code = 503
    return HealthResponse(
        status="ok" if healthy else "degraded",
        environment=settings.environment,
        demo_db="ok" if demo_ok else "unavailable",
        app_db="ok" if app_ok else "unavailable",
        ai_providers_configured=providers,
    )
